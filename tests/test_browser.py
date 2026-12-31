import json

import pytest

from socrates.agents.researcher import Researcher
from socrates.core.errors import PlanningError
from socrates.core.models import Page, Subskill
from socrates.research.browser import SEARCH_PAGES, BrowserSearch, relevance

ARTICLE = "https://www.freecodecamp.org/news/memoization/"


class FakeBrowser(BrowserSearch):
    def __init__(self, root, blocked=()):
        super().__init__(root)
        self.blocked = blocked
        self.url = ""

    def _call(self, tool, arguments):
        if tool == "browser_navigate":
            self.url = arguments["url"]
            refused = any(host in self.url for host in self.blocked)
            return "### Page\n- HTTP status: 429" if refused else "### Page"
        if self.url == ARTICLE:
            value = {"title": "Memoization", "url": ARTICLE, "extract": "Store results."}
        elif "freecodecamp" in self.url:
            value = [
                {"title": "Memoization explained", "url": f"{ARTICLE}#top"},
                {"title": "Oboe lesson", "url": "https://www.freecodecamp.org/news/oboe/"},
            ]
        else:
            value = []
        return f"### Result\n{json.dumps(value)}\n### Ran Playwright code\n```js\n```"


def test_reads_only_relevant_results(tmp_path):
    pages = FakeBrowser(tmp_path)("memoization tutorial")
    assert [(page.url, page.extract) for page in pages] == [(ARTICLE, "Store results.")]


def test_skips_a_site_that_refuses(tmp_path):
    assert FakeBrowser(tmp_path, blocked=["ocw.mit.edu"])("memoization")


def test_reports_when_every_site_refuses(tmp_path):
    with pytest.raises(PlanningError, match="No learning site"):
        FakeBrowser(tmp_path, blocked=["https://"])("memoization")


def test_relevance_ignores_filler_words_and_plurals():
    assert relevance("how to use graphs", "Use a Graph") == 1
    assert relevance("dynamic programming", "Dynamic queues") == 0.5
    assert all("{}" in page for page in SEARCH_PAGES)


def test_missing_server_explains_the_fix(tmp_path, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _: "node")
    with pytest.raises(PlanningError, match="npm install"), BrowserSearch(tmp_path):
        pass


def test_falls_back_to_the_topic_when_a_subskill_finds_nothing():
    page = Page(title="t", url="https://example.com", extract="e")
    subskill = Subskill(
        id="a", name="A", summary="", search_query="narrow", learning_outcomes=[],
        prerequisite_ids=[], starting_level=1, estimated_hours=1,
    )
    search = {"narrow": [], "broad": [page]}.__getitem__
    assert Researcher(search).run(subskill, "broad") == [page]
