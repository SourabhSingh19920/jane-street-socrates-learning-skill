from socrates.core.models import Subskill


def order_subskills(subskills: list[Subskill]) -> list[Subskill]:
    remaining = list(subskills)
    done: set[str] = set()
    ordered: list[Subskill] = []
    while remaining:
        ready = next((s for s in remaining if set(s.prerequisite_ids) <= done), None)
        if ready is None:
            raise ValueError("Prerequisites are circular or refer to unknown subskills.")
        remaining.remove(ready)
        done.add(ready.id)
        ordered.append(ready)
    return ordered
