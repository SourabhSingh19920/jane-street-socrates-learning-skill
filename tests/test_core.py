import pytest

from socrates.config import api_url
from socrates.core.models import Page, SkillMap
from socrates.core.ordering import order_subskills
from socrates.core.rules import check_skill_map
from socrates.core.scheduler import build_schedule
from socrates.core.sources import SourceRegistry
from tests.fakes import IDS, skill_map


def subskills():
    return SkillMap.model_validate(skill_map()).subskills


def test_orders_by_prerequisite():
    assert [s.id for s in order_subskills(subskills())] == IDS


def test_rejects_cycles():
    items = subskills()
    items[-1].prerequisite_ids = [IDS[-1]]
    with pytest.raises(ValueError):
        order_subskills(items)
    assert check_skill_map(SkillMap(topic="t", overview="o", subskills=items))


@pytest.mark.parametrize("hours", [1, 3, 6, 40])
def test_schedule_allocates_all_hours_within_capacity(hours):
    weeks = build_schedule(order_subskills(subskills()), hours)
    assert sum(f.hours for w in weeks for f in w.focus) == pytest.approx(16)
    assert all(sum(f.hours for f in w.focus) <= hours + 1e-6 for w in weeks)
    assert weeks[-1].review_ids == IDS


def test_sources_are_deduplicated_and_unsafe_urls_dropped():
    registry = SourceRegistry()
    page = Page(title="A", url="https://a.org/x", extract="alpha\nbeta")
    unsafe = Page(title="bad", url="javascript:alert(1)", extract="x")
    note = registry.annotate("s", [page, page, unsafe])
    assert note.text == "[S1] A: alpha beta"
    assert [s.url for s in registry.sources] == ["https://a.org/x"]


@pytest.mark.parametrize(
    "url", ["localhost:11434", "http://localhost:11434/", "http://localhost:11434/v1/"]
)
def test_ollama_url_is_normalised(url):
    assert api_url(url) == "http://localhost:11434/v1"
