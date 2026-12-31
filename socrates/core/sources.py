from urllib.parse import urlsplit

from socrates.core.models import Page, ResearchNote, Source

EXTRACT_LIMIT = 500


class SourceRegistry:
    def __init__(self) -> None:
        self._by_url: dict[str, Source] = {}

    @property
    def sources(self) -> list[Source]:
        return list(self._by_url.values())

    def register(self, page: Page) -> Source | None:
        if urlsplit(page.url).scheme not in {"http", "https"}:
            return None
        if page.url not in self._by_url:
            source_id = f"S{len(self._by_url) + 1}"
            self._by_url[page.url] = Source(id=source_id, title=page.title, url=page.url)
        return self._by_url[page.url]

    def annotate(self, subskill_id: str, pages: list[Page]) -> ResearchNote:
        entries = {}
        for page in pages:
            source = self.register(page)
            if source:
                extract = " ".join(page.extract.split())[:EXTRACT_LIMIT]
                entries[source.id] = f"[{source.id}] {source.title}: {extract}"
        return ResearchNote(
            subskill_id=subskill_id,
            text="\n".join(entries.values()),
            source_ids=list(entries),
        )
