from socrates.core.models import (
    Assessments,
    AuditItem,
    Module,
    ModuleDraft,
    SkillMap,
    Source,
)
from socrates.core.ordering import order_subskills


def check_skill_map(skill_map: SkillMap) -> list[str]:
    issues = []
    subskills = skill_map.subskills
    ids = [s.id for s in subskills]
    if not 4 <= len(subskills) <= 10:
        issues.append(f"Provide 4 to 10 subskills, not {len(subskills)}.")
    if len(set(ids)) != len(ids):
        issues.append("Every subskill id must be unique.")
    else:
        try:
            order_subskills(subskills)
        except ValueError as error:
            issues.append(str(error))
    for subskill in subskills:
        if not 0 <= subskill.starting_level <= 5:
            issues.append(f"{subskill.id}: starting_level must be between 0 and 5.")
        if not 0.5 <= subskill.estimated_hours <= 60:
            issues.append(f"{subskill.id}: estimated_hours must be between 0.5 and 60.")
        if not subskill.learning_outcomes:
            issues.append(f"{subskill.id}: add at least one learning outcome.")
    return issues


def check_module(module: ModuleDraft, target_level: int, source_ids: set[str]) -> list[str]:
    issues = []
    if len(module.contents) < 3:
        issues.append("List at least 3 content items.")
    if len(module.questions) < 3:
        issues.append("Write at least 3 Socratic questions.")
    if len({q.technique for q in module.questions}) < 2:
        issues.append("Use at least 2 different questioning techniques.")
    if not module.misconceptions:
        issues.append("Include at least 1 misconception.")
    if len(module.mastery_checks) < 2:
        issues.append("Provide at least 2 independent mastery checks.")
    if not any(c.unprompted_recall for c in module.mastery_checks):
        issues.append("At least 1 mastery check must be unprompted recall.")
    if not any(c.level == target_level for c in module.mastery_checks):
        issues.append(f"At least 1 mastery check must be at target level {target_level}.")
    cited = {source_id for item in module.contents for source_id in item.source_ids}
    if cited - source_ids:
        issues.append(f"Unknown source ids: {', '.join(sorted(cited - source_ids))}.")
    if not cited & source_ids:
        issues.append("At least 1 content item must cite a retrieved source.")
    return issues


def check_assessments(assessments: Assessments, subskill_ids: list[str]) -> list[str]:
    issues = []
    known = set(subskill_ids)
    if not 3 <= len(assessments.diagnostic) <= 5:
        issues.append("The diagnostic must have 3 to 5 questions.")
    if not {"easy", "hard"} <= {q.difficulty for q in assessments.diagnostic}:
        issues.append("The diagnostic must span easy to hard.")
    probed = {i for q in assessments.diagnostic for i in q.subskill_ids}
    tested = {q.subskill_id for q in assessments.final_questions}
    if (probed | tested) - known:
        issues.append(f"Unknown subskill ids: {', '.join(sorted((probed | tested) - known))}.")
    if known - tested:
        issues.append(f"Final assessment is missing: {', '.join(sorted(known - tested))}.")
    if not assessments.integrative_problem.prompt.strip():
        issues.append("Include one integrative problem.")
    return issues


def audit_plan(
    skill_map: SkillMap,
    modules: list[Module],
    assessments: Assessments,
    sources: list[Source],
    target_level: int,
) -> list[AuditItem]:
    names = {s.id: s.name for s in skill_map.subskills}
    source_ids = {s.id for s in sources}
    return [
        AuditItem(
            rule="Skill map has 4-10 subskills in a valid order",
            issues=check_skill_map(skill_map),
        ),
        *[
            AuditItem(
                rule=f"{names[m.subskill_id]}: questions, mastery checks and citations",
                issues=check_module(m, target_level, source_ids),
            )
            for m in modules
        ],
        AuditItem(
            rule="Diagnostic and final assessment cover the skill map",
            issues=check_assessments(assessments, list(names)),
        ),
    ]
