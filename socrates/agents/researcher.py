from collections.abc import Callable

from socrates.core.models import Page, Subskill

Search = Callable[[str], list[Page]]


class Researcher:
    def __init__(self, search: Search) -> None:
        self._search = search

    def run(self, subskill: Subskill, topic: str) -> list[Page]:
        # Narrow phrases often find nothing, so fall back to pages about the whole topic.
        for query in dict.fromkeys([subskill.search_query.strip(), topic.strip()]):
            pages = self._search(query) if query else []
            if pages:
                return pages
        return []
