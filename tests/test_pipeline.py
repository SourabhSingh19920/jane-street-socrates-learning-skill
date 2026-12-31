from socrates.config import load_settings
from socrates.core.models import PlanRequest
from socrates.llm.skill import load_skill
from socrates.services.formatting import to_markdown
from socrates.services.pipeline import PlanningPipeline
from socrates.services.repository import PlanRepository
from tests.fakes import IDS, URL, FakeOllama, search


def build(fake):
    pipeline = PlanningPipeline(fake.gateway(), load_skill(load_settings().skill_path), search, 2)
    return pipeline.run(PlanRequest(topic="Dynamic programming"), lambda share, label: None)


def test_builds_a_cited_plan(tmp_path):
    fake = FakeOllama()
    plan = build(fake)
    assert [m.subskill_id for m in plan.modules] == IDS
    assert all(item.passed for item in plan.audit)
    assert f"[S1]({URL})" in to_markdown(plan)
    assert all("maieutic" in r["instructions"] for r in fake.requests)
    assert {r["model"] for r in fake.requests} == {"local"}
    repository = PlanRepository(tmp_path)
    repository.save(plan)
    assert repository.list() == [plan]


def test_invented_source_is_sent_back_for_correction():
    fake = FakeOllama(first_module_sources=["S99"])
    plan = build(fake)
    assert any("Unknown source ids: S99" in r["input"] for r in fake.requests)
    assert all(item.passed for item in plan.audit)
