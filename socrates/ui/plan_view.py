import streamlit as st

from socrates.core.models import LEVELS, Module, TeachingPlan
from socrates.services.formatting import cite, link, render_skill_map, to_markdown


def render_plan(plan: TeachingPlan) -> None:
    st.header(plan.skill_map.topic)
    st.write(plan.skill_map.overview)
    _render_downloads(plan)
    views = {
        "Skill map": _render_map,
        "Content": _render_content,
        "Schedule": _render_schedule,
        "Assessments": _render_assessments,
        "References": _render_references,
        "Rule check": _render_audit,
    }
    for tab, view in zip(st.tabs(list(views)), views.values()):
        with tab:
            view(plan)


def _render_downloads(plan: TeachingPlan) -> None:
    markdown, data, _ = st.columns([1, 1, 3])
    markdown.download_button(
        "Markdown", to_markdown(plan), f"plan-{plan.id}.md", "text/markdown", width="stretch"
    )
    data.download_button(
        "JSON",
        plan.model_dump_json(indent=2),
        f"plan-{plan.id}.json",
        "application/json",
        width="stretch",
    )


def _render_map(plan: TeachingPlan) -> None:
    st.code(render_skill_map(plan), language=None)
    st.caption(
        "Starting levels are estimates until the diagnostic is complete. "
        f"Target: {plan.request.target_level}/5, {LEVELS[plan.request.target_level]}."
    )
    names = {s.id: s.name for s in plan.skill_map.subskills}
    for subskill in plan.skill_map.subskills:
        needs = ", ".join(names[i] for i in subskill.prerequisite_ids) or "nothing"
        st.markdown(f"**{subskill.name}** ({subskill.estimated_hours:g} h). {subskill.summary}")
        st.caption(f"Builds on: {needs}")


def _render_content(plan: TeachingPlan) -> None:
    for number, module in enumerate(plan.modules, 1):
        with st.expander(f"{number}. {plan.subskill(module.subskill_id).name}", expanded=number == 1):
            _render_module(plan, module)


def _render_module(plan: TeachingPlan, module: Module) -> None:
    sources = plan.source_index()
    st.markdown("\n".join(f"- {o}" for o in plan.subskill(module.subskill_id).learning_outcomes))
    st.subheader("Content list")
    for number, item in enumerate(module.contents, 1):
        kind = item.kind.replace("_", " ")
        st.markdown(
            f"{number}. **{item.title}** ({kind}). {item.description} "
            f"{cite(item.source_ids, sources)}"
        )
    st.subheader("Socratic questions")
    for question in module.questions:
        st.markdown(f"**{question.prompt}**")
        st.caption(question.technique.replace("_", " ").capitalize())
        st.markdown(
            f"- Strong answer: {question.strong_answer}\n"
            f"- If wrong, ask: {question.narrower_follow_up}"
        )
    st.subheader("Misconceptions")
    for item in module.misconceptions:
        st.markdown(f"- {item.belief} **Ask:** {item.contradiction_question}")
    st.subheader(f"Exercise: {module.exercise.title}")
    st.markdown(module.exercise.instructions)
    st.markdown("\n".join(f"- {c}" for c in module.exercise.success_criteria))
    st.subheader("Mastery checks")
    for check in module.mastery_checks:
        recall = ", unprompted recall" if check.unprompted_recall else ""
        st.markdown(f"- **Level {check.level}{recall}:** {check.task} Evidence: {check.evidence}")


def _render_schedule(plan: TeachingPlan) -> None:
    names = {s.id: s.name for s in plan.skill_map.subskills}
    st.table(
        [
            {
                "Week": week.number,
                "Focus": ", ".join(f"{names[f.subskill_id]} ({f.hours:g} h)" for f in week.focus)
                or "Final assessment",
                "Spaced review": ", ".join(names[i] for i in week.review_ids) or "None",
                "Milestone": week.milestone,
            }
            for week in plan.schedule
        ]
    )


def _render_assessments(plan: TeachingPlan) -> None:
    names = {s.id: s.name for s in plan.skill_map.subskills}
    st.subheader("Diagnostic")
    st.caption("Ask one question at a time and teach nothing until it is complete.")
    for number, question in enumerate(plan.assessments.diagnostic, 1):
        st.markdown(f"{number}. **{question.difficulty.capitalize()}:** {question.prompt}")
        st.caption(f"Reveals: {question.reveals}")
    st.subheader("Final assessment")
    for number, question in enumerate(plan.assessments.final_questions, 1):
        name = names.get(question.subskill_id, question.subskill_id)
        st.markdown(f"{number}. **{name}:** {question.prompt}")
        st.caption(f"Passing answer: {question.passing_answer}")
    problem = plan.assessments.integrative_problem
    st.subheader("Integrative problem")
    st.markdown(problem.prompt)
    st.markdown("\n".join(f"- {c}" for c in problem.success_criteria))


def _render_references(plan: TeachingPlan) -> None:
    if not plan.sources:
        st.info("No matching references were found for this plan.")
        return
    used: dict[str, list[str]] = {}
    for note in plan.research:
        for source_id in note.source_ids:
            used.setdefault(source_id, []).append(plan.subskill(note.subskill_id).name)
    for source in plan.sources:
        st.markdown(f"**{source.id}** {link(source.title, source.url)}")
        st.caption(f"Found for: {', '.join(used.get(source.id, []))}")


def _render_audit(plan: TeachingPlan) -> None:
    st.caption("Code checks of the plan against the rules in the Socratic tutor skill.")
    for item in plan.audit:
        if item.passed:
            st.markdown(f":material/check_circle: {item.rule}")
        else:
            st.warning(f"{item.rule}\n\n" + "\n".join(f"- {issue}" for issue in item.issues))
