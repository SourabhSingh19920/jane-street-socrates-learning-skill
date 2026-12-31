from socrates.core.models import FocusBlock, Subskill, Week

REVIEW_GAPS = (1, 2, 4)
REVIEW_SHARE = 0.2


def build_schedule(ordered: list[Subskill], weekly_hours: int) -> list[Week]:
    weeks: list[Week] = []
    finished: dict[str, int] = {}
    queue = [(s.id, round(s.estimated_hours, 1)) for s in ordered]
    names = {s.id: s.name for s in ordered}
    while queue:
        number = len(weeks) + 1
        reviews = _due_reviews(finished, number)
        capacity = round(weekly_hours * (1 - REVIEW_SHARE if reviews else 1), 1)
        focus: list[FocusBlock] = []
        completed: list[str] = []
        while queue and capacity >= 0.1:
            subskill_id, hours = queue.pop(0)
            spent = min(hours, capacity)
            focus.append(FocusBlock(subskill_id=subskill_id, hours=round(spent, 1)))
            capacity = round(capacity - spent, 1)
            left = round(hours - spent, 1)
            if left > 0:
                queue.insert(0, (subskill_id, left))
            else:
                finished[subskill_id] = number
                completed.append(names[subskill_id])
        milestone = (
            f"Pass the mastery checks for {', '.join(completed)}"
            if completed
            else f"Continue {names[focus[-1].subskill_id]}"
        )
        weeks.append(Week(number=number, focus=focus, review_ids=reviews, milestone=milestone))
    weeks.append(
        Week(
            number=len(weeks) + 1,
            focus=[],
            review_ids=[s.id for s in ordered],
            milestone="Pass the final mixed assessment and the integrative problem",
        )
    )
    return weeks


def _due_reviews(finished: dict[str, int], week: int) -> list[str]:
    return [i for i, done in finished.items() if week - done in REVIEW_GAPS]
