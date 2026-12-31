from socrates.agents.base import Agent, describe_request
from socrates.core.models import Module, ModuleDraft, PlanRequest, ResearchNote, Subskill
from socrates.core.rules import check_module


class ModuleDesigner(Agent):
    def run(
        self,
        request: PlanRequest,
        subskill: Subskill,
        note: ResearchNote,
    ) -> Module:
        allowed = set(note.source_ids)

        def check(draft: ModuleDraft) -> list[str]:
            issues = check_module(draft, request.target_level, allowed)
            return [issue for issue in issues if "must cite" not in issue]

        prompt = (
            f"{describe_request(request)}\n\n"
            f"Design the module for this subskill:\n{subskill.model_dump_json()}\n\n"
            f"<research>\n{note.text or 'No sources found.'}\n</research>\n\n"
            "Provide:\n"
            "- 3 to 6 content items in teaching order; put the ids of supporting sources in "
            "source_ids, without brackets and using only ids listed above, cite only sources that are "
            "clearly about the item, and leave it empty when none apply\n"
            "- 3 to 6 Socratic questions using varied techniques, each with a narrower follow-up "
            "that exposes a wrong answer without revealing the right one\n"
            "- 1 to 3 misconceptions with a question that exposes the contradiction\n"
            "- 1 practical exercise with checkable output\n"
            "- 2 to 4 independent mastery checks, at least one unprompted recall and at least one "
            f"at level {request.target_level}; a level 5 check needs an edge case and teaching it back"
        )
        draft = self._gateway.generate(self._instructions, prompt, ModuleDraft, check)
        contents = [
            item.model_copy(update={"source_ids": [i for i in item.source_ids if i in allowed]})
            for item in draft.contents
        ]
        return Module(**{**draft.model_dump(), "contents": contents, "subskill_id": subskill.id})
