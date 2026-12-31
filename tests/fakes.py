import json

import httpx2
from openai import OpenAI

from socrates.core.models import Page
from socrates.llm.gateway import OllamaGateway

IDS = ["recursion", "memoization", "tabulation", "state-design"]
URL = "https://en.wikipedia.org/wiki/Memoization"


def search(query: str) -> list[Page]:
    return [Page(title="Memoization", url=URL, extract=f"About {query}")]


def skill_map() -> dict:
    return {
        "topic": "Dynamic programming",
        "overview": "Overlapping subproblems.",
        "subskills": [
            {
                "id": i,
                "name": i.title(),
                "summary": f"About {i}",
                "search_query": i,
                "learning_outcomes": [f"Use {i}"],
                "prerequisite_ids": IDS[n - 1 : n] if n else [],
                "starting_level": 1,
                "estimated_hours": 4,
            }
            for n, i in reversed(list(enumerate(IDS)))
        ],
    }


def module(source_ids: list[str]) -> dict:
    return {
        "contents": [
            {"title": f"Item {n}", "description": "d", "kind": "concept", "source_ids": source_ids}
            for n in range(3)
        ],
        "questions": [
            {"prompt": "p", "technique": t, "strong_answer": "a", "narrower_follow_up": "f"}
            for t in ("predict", "explain_why", "apply")
        ],
        "misconceptions": [{"belief": "b", "contradiction_question": "c"}],
        "exercise": {"title": "e", "instructions": "i", "success_criteria": ["s"]},
        "mastery_checks": [
            {"task": "t", "evidence": "e", "level": 3, "unprompted_recall": True},
            {"task": "t", "evidence": "e", "level": 4, "unprompted_recall": False},
        ],
    }


def assessments() -> dict:
    return {
        "diagnostic": [
            {"prompt": "p", "difficulty": d, "subskill_ids": IDS, "reveals": "r"}
            for d in ("easy", "medium", "hard")
        ],
        "final_questions": [
            {"subskill_id": i, "prompt": "p", "passing_answer": "a"} for i in IDS
        ],
        "integrative_problem": {"prompt": "p", "success_criteria": ["s"]},
    }


class FakeOllama:
    def __init__(self, first_module_sources: list[str] | None = None) -> None:
        self.requests: list[dict] = []
        self._bad_sources = first_module_sources

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        name = body["text"]["format"]["name"]
        if name == "ModuleDraft":
            sources, self._bad_sources = self._bad_sources or ["S1"], None
            return self._respond(body, json.dumps(module(sources)))
        payload = {"SkillMap": skill_map, "Assessments": assessments}[name]()
        return self._respond(body, json.dumps(payload))

    def _respond(self, body: dict, text: str) -> httpx2.Response:
        content = {"type": "output_text", "text": text, "annotations": []}
        message = {
            "id": "m",
            "type": "message",
            "role": "assistant",
            "status": "completed",
            "content": [content],
        }
        return httpx2.Response(
            200,
            json={
                "id": "r",
                "object": "response",
                "created_at": 0,
                "status": "completed",
                "model": body["model"],
                "output": [message],
                "parallel_tool_calls": True,
                "tool_choice": "auto",
                "tools": [],
            },
        )

    def client(self) -> OpenAI:
        return OpenAI(
            base_url="http://ollama.test/v1", api_key="ollama", http_client=httpx2.Client(transport=httpx2.MockTransport(self))
        )

    def gateway(self) -> OllamaGateway:
        return OllamaGateway(self.client(), "local")
