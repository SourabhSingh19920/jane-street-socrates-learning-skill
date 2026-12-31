from socrates.agents.base import Agent, describe_request
from socrates.core.models import Assessments, PlanRequest, SkillMap
from socrates.core.rules import check_assessments


class Assessor(Agent):
    def run(self, request: PlanRequest, skill_map: SkillMap) -> Assessments:
        ids = [s.id for s in skill_map.subskills]
        prompt = (
            f"{describe_request(request)}\n\nSkill map:\n{skill_map.model_dump_json()}\n\n"
            "Write a diagnostic of 3 to 5 probing questions from easy to hard that places the "
            "learner across the subskills, stating what each answer reveals. Then write the final "
            "mixed assessment: at least one question for every subskill id, plus one integrative "
            "problem that combines several subskills."
        )
        return self._gateway.generate(
            self._instructions, prompt, Assessments, lambda a: check_assessments(a, ids)
        )
