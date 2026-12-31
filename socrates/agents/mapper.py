from socrates.agents.base import Agent, describe_request
from socrates.core.errors import PlanningError
from socrates.core.models import PlanRequest, SkillMap
from socrates.core.ordering import order_subskills
from socrates.core.rules import check_skill_map


class SkillMapper(Agent):
    def run(self, request: PlanRequest) -> SkillMap:
        prompt = (
            f"{describe_request(request)}\n\n"
            "Break the topic into 4 to 10 concrete subskills. If it is broad, choose the branch "
            "that best serves the goal and say so in the overview. Use short kebab-case ids. "
            "prerequisite_ids may only refer to other subskills in this map and must not be "
            "circular. Estimate realistic study hours to move from the starting level to the "
            "target level, between 0.5 and 60 per subskill. search_query is a 1 to 3 word "
            "phrase for searching tutorial websites. Use the best-known name of the subskill's "
            "central concept, such as 'binary search' or 'hash table', without extra detail."
        )
        draft = self._gateway.generate(self._instructions, prompt, SkillMap, check_skill_map)
        issues = check_skill_map(draft)
        if issues:
            raise PlanningError("No valid skill map was produced: " + " ".join(issues))
        return draft.model_copy(update={"subskills": order_subskills(draft.subskills)})
