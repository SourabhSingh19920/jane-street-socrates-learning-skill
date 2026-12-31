import json
import re
import shutil
from contextlib import ExitStack
from pathlib import Path
from threading import Lock
from typing import Any, Self
from urllib.parse import quote, urldefrag, urlsplit

from anyio.from_thread import start_blocking_portal
from mcp import Client, MCPError, StdioServerParameters

from socrates.core.errors import PlanningError
from socrates.core.models import Page

SERVER = Path("node_modules", "@playwright", "mcp", "cli.js")

# General search engines refuse automated browsers, so each site's own search page is used.
# Every address here is allowed by that site's robots.txt.
SEARCH_PAGES = (
    "https://www.freecodecamp.org/news/search/?query={}",
    "https://ocw.mit.edu/search/?q={}",
    "https://developer.mozilla.org/en-US/search?q={}",
    "https://docs.python.org/3/search.html?q={}",
)
STOP_WORDS = set(
    "a an and for how in of on the to with vs basics dp example examples "
    "explanation explained introduction tutorial".split()
)

# Results are often drawn by scripts after loading, so wait until the link count stops changing.
READ_LINKS = """async () => {
  const all = root => [...root.querySelectorAll('*')]
    .flatMap(e => [e, ...(e.shadowRoot ? all(e.shadowRoot) : [])]);
  const read = () => all(document)
    .filter(e => e.matches('a[href]') && e.host === location.host && !e.closest('nav, footer'))
    .map(a => ({title: a.innerText.trim(), url: a.href}))
    .filter(link => link.title);
  let links = read();
  for (let i = 0, steady = 0; i < 12 && steady < 4; i++) {
    await new Promise(done => setTimeout(done, 500));
    const next = read();
    steady = next.length === links.length ? steady + 1 : 0;
    links = next;
  }
  return links;
}"""
READ_PAGE = """() => {
  const root = document.querySelector('article, main, [role=main]') || document.body;
  const paragraphs = [...root.querySelectorAll('p')]
    .map(p => p.innerText.trim()).filter(text => text.length > 60);
  return {title: document.title, url: location.href, extract: paragraphs.join(' ').slice(0, 2000)};
}"""


def words(text: str) -> set[str]:
    found = re.findall(r"[a-z0-9+#]+", text.lower())
    return {word.removesuffix("s") for word in found if word not in STOP_WORDS}


def relevance(query: str, title: str) -> float:
    wanted = words(query)
    return len(wanted & words(title)) / len(wanted) if wanted else 0.0


class BrowserSearch:
    """Searches learning sites in Chrome through the Playwright MCP server."""

    def __init__(self, root: Path, limit: int = 4, per_site: int = 3, timeout: int = 60) -> None:
        self._root = root
        self._limit = limit
        self._per_site = per_site
        self._timeout = timeout
        self._lock = Lock()
        self._found: dict[str, list[Page]] = {}

    def __enter__(self) -> Self:
        node = shutil.which("node")
        if not node:
            raise PlanningError("Node.js is needed to control Chrome. Install it from nodejs.org.")
        if not (self._root / SERVER).exists():
            raise PlanningError("The Playwright MCP server is missing. Run: npm install")
        server = StdioServerParameters(
            command=node,
            args=[
                str(self._root / SERVER),
                "--browser=chrome",
                "--headless",
                "--isolated",
                "--snapshot-mode=none",
                f"--output-dir={self._root / 'data' / 'browser'}",
            ],
            cwd=self._root,
        )
        with ExitStack() as stack:
            self._portal = stack.enter_context(start_blocking_portal())
            client = Client(server, read_timeout_seconds=self._timeout)
            try:
                self._client = stack.enter_context(self._portal.wrap_async_context_manager(client))
            except Exception as error:
                raise PlanningError(f"The Playwright MCP server did not start: {error}") from error
            self._stack = stack.pop_all()
        return self

    def __exit__(self, *details: object) -> None:
        self._stack.__exit__(*details)

    def __call__(self, query: str) -> list[Page]:
        # There is one browser tab, so searches from different threads take turns.
        with self._lock:
            if query not in self._found:
                self._found[query] = self._search(query)
            return self._found[query]

    def _search(self, query: str) -> list[Page]:
        # Site searches often need every word to match, so leave out the filler.
        query = " ".join(w for w in query.split() if w.lower() not in STOP_WORDS) or query
        ranked: list[tuple[float, str]] = []
        failures = []
        for search_page in SEARCH_PAGES:
            try:
                links = self._open(search_page.format(quote(query)), READ_LINKS)
            except PlanningError as error:
                failures.append(str(error))
                continue
            ranked += self._best_links(query, links)
            if len(ranked) >= self._limit:
                break
        if len(failures) == len(SEARCH_PAGES):
            raise PlanningError(f"No learning site could be searched. {failures[0]}")

        pages: list[Page] = []
        for _, url in sorted(ranked, key=lambda item: item[0], reverse=True):
            if len(pages) == self._limit:
                break
            try:
                page = Page(**self._open(url, READ_PAGE))
            except PlanningError:
                continue
            if page.extract:
                pages.append(page)
        return pages

    def _best_links(self, query: str, links: list[dict[str, str]]) -> list[tuple[float, str]]:
        scores: dict[str, float] = {}
        for link in links:
            url = urldefrag(link["url"]).url
            score = relevance(query, link["title"])
            if score > 0.5 and "search" not in urlsplit(url).path:
                scores[url] = max(score, scores.get(url, 0.0))
        best = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return [(score, url) for url, score in best[: self._per_site]]

    def _open(self, url: str, script: str) -> Any:
        opened = self._call("browser_navigate", {"url": url})
        status = re.search(r"^- HTTP status: ([45]\d\d.*)$", opened, re.MULTILINE)
        if status:
            raise PlanningError(f"{urlsplit(url).netloc} answered {status[1]}")
        try:
            text = self._call("browser_evaluate", {"function": script})
        except PlanningError:
            # A page that redirects itself interrupts the first read.
            text = self._call("browser_evaluate", {"function": script})
        try:
            return json.JSONDecoder().raw_decode(text.split("### Result\n", 1)[1])[0]
        except (IndexError, ValueError) as error:
            raise PlanningError(f"{urlsplit(url).netloc} could not be read") from error

    def _call(self, tool: str, arguments: dict[str, str]) -> str:
        try:
            result = self._portal.call(self._client.call_tool, tool, arguments)
        except MCPError as error:
            raise PlanningError(f"The browser stopped responding: {error}") from error
        text = "\n".join(part.text for part in result.content if part.type == "text")
        if result.is_error:
            raise PlanningError(f"The browser reported a problem: {text[:300]}")
        return text
