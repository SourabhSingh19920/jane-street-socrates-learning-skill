from socrates.core.models import LEVELS, Source, TeachingPlan


def link(label: str, url: str) -> str:
    safe_label = label.replace("[", "(").replace("]", ")")
    safe_url = url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")
    return f"[{safe_label}]({safe_url})"


def cite(source_ids: list[str], sources: dict[str, Source]) -> str:
    return " ".join(link(i, sources[i].url) for i in source_ids if i in sources)


def render_skill_map(plan: TeachingPlan) -> str:
    subskills = plan.skill_map.subskills
    width = max(len(s.name) for s in subskills)
    percent = round(100 * sum(s.starting_level for s in subskills) / (5 * len(subskills)))
    rule = "-" * (width + 45)
    rows = [f"Topic: {plan.skill_map.topic}    overall: {percent}%", rule]
    for subskill in subskills:
        level = subskill.starting_level
        bar = "█" * (2 * level) + "░" * (10 - 2 * level)
        rows.append(f"{subskill.name:<{width}}  [{bar}]  {level}/5  {LEVELS[level]}")
    return "\n".join([*rows, rule])


def to_markdown(plan: TeachingPlan) -> str:
    sources = plan.source_index()
    names = {s.id: s.name for s in plan.skill_map.subskills}
    out = [
        f"# Teaching plan: {plan.skill_map.topic}",
        plan.skill_map.overview,
        f"Target level: {plan.request.target_level}/5 ({LEVELS[plan.request.target_level]})  \n"
        f"Pace: {plan.request.weekly_hours} hours per week over {len(plan.schedule)} weeks",
        "## Skill map",
        f"```text\n{render_skill_map(plan)}\n```",
        "Starting levels are estimates until the diagnostic is complete.",
        "## Diagnostic",
        "\n".join(
            f"{n}. **{q.difficulty.title()}:** {q.prompt}\n   - Reveals: {q.reveals}"
            for n, q in enumerate(plan.assessments.diagnostic, 1)
        ),
        "## Content",
    ]
    for number, module in enumerate(plan.modules, 1):
        subskill = plan.subskill(module.subskill_id)
        out += [
            f"### {number}. {subskill.name}",
            subskill.summary,
            "**Outcomes**",
            _bullets(subskill.learning_outcomes),
            "**Content list**",
            "\n".join(
                f"{n}. **{c.title}** ({c.kind.replace('_', ' ')}): {c.description} "
                f"{cite(c.source_ids, sources)}".rstrip()
                for n, c in enumerate(module.contents, 1)
            ),
            "**Socratic questions**",
            "\n".join(
                f"{n}. {q.prompt}\n   - Strong answer: {q.strong_answer}\n"
                f"   - If wrong, ask: {q.narrower_follow_up}"
                for n, q in enumerate(module.questions, 1)
            ),
            "**Misconceptions**",
            _bullets([f"{m.belief} Ask: {m.contradiction_question}" for m in module.misconceptions]),
            f"**Exercise: {module.exercise.title}**",
            module.exercise.instructions,
            _bullets(module.exercise.success_criteria),
            "**Mastery checks**",
            _bullets(
                [
                    f"Level {c.level}{', unprompted recall' if c.unprompted_recall else ''}: "
                    f"{c.task} Evidence: {c.evidence}"
                    for c in module.mastery_checks
                ]
            ),
        ]
    out.append("## Schedule")
    for week in plan.schedule:
        focus = ", ".join(f"{names[f.subskill_id]} ({f.hours:g} h)" for f in week.focus)
        reviews = ", ".join(names[i] for i in week.review_ids)
        out.append(
            f"**Week {week.number}**\n\n"
            + _bullets(
                [
                    f"Focus: {focus or 'Final assessment'}",
                    f"Spaced review: {reviews or 'none'}",
                    f"Milestone: {week.milestone}",
                ]
            )
        )
    problem = plan.assessments.integrative_problem
    out += [
        "## Final assessment",
        "\n".join(
            f"{n}. **{names.get(q.subskill_id, q.subskill_id)}:** {q.prompt}\n"
            f"   - Passing answer: {q.passing_answer}"
            for n, q in enumerate(plan.assessments.final_questions, 1)
        ),
        "### Integrative problem",
        problem.prompt,
        _bullets(problem.success_criteria),
        "## References",
        "\n".join(f"- {s.id}: {link(s.title, s.url)}" for s in plan.sources) or "No sources found.",
    ]
    return "\n\n".join(out) + "\n"


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)
