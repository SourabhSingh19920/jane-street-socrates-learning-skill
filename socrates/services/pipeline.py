from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import TypeVar

from socrates.agents.assessor import Assessor
from socrates.agents.mapper import SkillMapper
from socrates.agents.module_designer import ModuleDesigner
from socrates.agents.researcher import Researcher, Search
from socrates.core.models import PlanRequest, Subskill, TeachingPlan
from socrates.core.rules import audit_plan
from socrates.core.scheduler import build_schedule
from socrates.core.sources import SourceRegistry
from socrates.llm.gateway import Gateway
from socrates.llm.skill import Skill

R = TypeVar("R")
Progress = Callable[[float, str], None]


class PlanningPipeline:
    def __init__(
        self, gateway: Gateway, skill: Skill, search: Search, max_workers: int = 1
    ) -> None:
        self._mapper = SkillMapper(gateway, skill)
        self._researcher = Researcher(search)
        self._designer = ModuleDesigner(gateway, skill)
        self._assessor = Assessor(gateway, skill)
        self._max_workers = max_workers

    def run(self, request: PlanRequest, progress: Progress) -> TeachingPlan:
        progress(0.02, "Mapping the skill")
        skill_map = self._mapper.run(request)
        subskills = skill_map.subskills

        results = self._fan_out(
            subskills,
            lambda s: self._researcher.run(s, skill_map.topic),
            lambda share, s: progress(0.12 + 0.08 * share, f"Researched {s.name}"),
        )
        registry = SourceRegistry()
        notes = {s.id: registry.annotate(s.id, results[s.id]) for s in subskills}
        sources = registry.sources

        modules = self._fan_out(
            subskills,
            lambda s: self._designer.run(request, s, notes[s.id]),
            lambda share, s: progress(0.2 + 0.65 * share, f"Designed {s.name}"),
        )
        ordered_modules = [modules[s.id] for s in subskills]

        cited = {i for m in ordered_modules for c in m.contents for i in c.source_ids}
        sources = [source for source in sources if source.id in cited]

        progress(0.87, "Writing the diagnostic and final assessment")
        assessments = self._assessor.run(request, skill_map)

        progress(0.97, "Scheduling and checking against the skill rules")
        plan = TeachingPlan(
            request=request,
            skill_map=skill_map,
            modules=ordered_modules,
            assessments=assessments,
            research=[notes[s.id] for s in subskills],
            sources=sources,
            schedule=build_schedule(subskills, request.weekly_hours),
            audit=audit_plan(
                skill_map, ordered_modules, assessments, sources, request.target_level
            ),
        )
        progress(1.0, "Plan ready")
        return plan

    def _fan_out(
        self,
        subskills: list[Subskill],
        work: Callable[[Subskill], R],
        report: Callable[[float, Subskill], None],
    ) -> dict[str, R]:
        results: dict[str, R] = {}
        executor = ThreadPoolExecutor(max_workers=self._max_workers)
        try:
            futures = {executor.submit(work, s): s for s in subskills}
            for future in as_completed(futures):
                subskill = futures[future]
                results[subskill.id] = future.result()
                report(len(results) / len(subskills), subskill)
        finally:
            executor.shutdown(cancel_futures=True)
        return results
