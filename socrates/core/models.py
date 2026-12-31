from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

LEVELS = {
    0: "unaware",
    1: "heard of it",
    2: "can follow along",
    3: "can do with help",
    4: "can do independently",
    5: "can teach it and handle edge cases",
}


class PlanRequest(BaseModel):
    topic: str
    goal: str = ""
    current_level: int = 1
    target_level: int = 4
    weekly_hours: int = 6


class Subskill(BaseModel):
    id: str
    name: str
    summary: str
    search_query: str
    learning_outcomes: list[str]
    prerequisite_ids: list[str]
    starting_level: int
    estimated_hours: float


class SkillMap(BaseModel):
    topic: str
    overview: str
    subskills: list[Subskill]


class ContentItem(BaseModel):
    title: str
    description: str
    kind: Literal["concept", "worked_example", "practice", "reading"]
    source_ids: list[str]


class SocraticQuestion(BaseModel):
    prompt: str
    technique: Literal["predict", "explain_why", "find_the_flaw", "apply", "connect"]
    strong_answer: str
    narrower_follow_up: str


class Misconception(BaseModel):
    belief: str
    contradiction_question: str


class Exercise(BaseModel):
    title: str
    instructions: str
    success_criteria: list[str]


class MasteryCheck(BaseModel):
    task: str
    evidence: str
    level: int
    unprompted_recall: bool


class ModuleDraft(BaseModel):
    contents: list[ContentItem]
    questions: list[SocraticQuestion]
    misconceptions: list[Misconception]
    exercise: Exercise
    mastery_checks: list[MasteryCheck]


class Module(ModuleDraft):
    subskill_id: str


class DiagnosticQuestion(BaseModel):
    prompt: str
    difficulty: Literal["easy", "medium", "hard"]
    subskill_ids: list[str]
    reveals: str


class FinalQuestion(BaseModel):
    subskill_id: str
    prompt: str
    passing_answer: str


class IntegrativeProblem(BaseModel):
    prompt: str
    success_criteria: list[str]


class Assessments(BaseModel):
    diagnostic: list[DiagnosticQuestion]
    final_questions: list[FinalQuestion]
    integrative_problem: IntegrativeProblem


class Page(BaseModel):
    title: str
    url: str
    extract: str


class Source(BaseModel):
    id: str
    title: str
    url: str


class ResearchNote(BaseModel):
    subskill_id: str
    text: str
    source_ids: list[str]


class FocusBlock(BaseModel):
    subskill_id: str
    hours: float


class Week(BaseModel):
    number: int
    focus: list[FocusBlock]
    review_ids: list[str]
    milestone: str


class AuditItem(BaseModel):
    rule: str
    issues: list[str]

    @property
    def passed(self) -> bool:
        return not self.issues


class TeachingPlan(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    request: PlanRequest
    skill_map: SkillMap
    modules: list[Module]
    assessments: Assessments
    research: list[ResearchNote]
    sources: list[Source]
    schedule: list[Week]
    audit: list[AuditItem]

    def subskill(self, subskill_id: str) -> Subskill:
        return next(s for s in self.skill_map.subskills if s.id == subskill_id)

    def source_index(self) -> dict[str, Source]:
        return {source.id: source for source in self.sources}
