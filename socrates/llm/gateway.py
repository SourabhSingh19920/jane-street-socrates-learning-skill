from collections.abc import Callable
from typing import Protocol, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from socrates.core.errors import PlanningError

T = TypeVar("T", bound=BaseModel)


class Gateway(Protocol):
    def generate(
        self,
        instructions: str,
        prompt: str,
        schema: type[T],
        check: Callable[[T], list[str]],
    ) -> T: ...


class OllamaGateway:
    def __init__(self, client: OpenAI, model: str, attempts: int = 3) -> None:
        self._client = client
        self._model = model
        self._attempts = attempts

    def generate(
        self,
        instructions: str,
        prompt: str,
        schema: type[T],
        check: Callable[[T], list[str]],
    ) -> T:
        request = prompt
        latest: T | None = None
        for _ in range(self._attempts):
            try:
                response = self._client.responses.parse(
                    model=self._model,
                    instructions=instructions,
                    input=request,
                    text_format=schema,
                    reasoning={"effort": "none"},
                    store=False,
                )
            except ValidationError:
                continue
            if response.output_parsed is None:
                continue
            latest = response.output_parsed
            issues = check(latest)
            if not issues:
                return latest
            request = "\n\n".join(
                [
                    prompt,
                    f"Your previous draft:\n{latest.model_dump_json()}",
                    "Correct these problems and return the full result:\n- " + "\n- ".join(issues),
                ]
            )
        if latest is None:
            raise PlanningError(
                "The model did not return a complete result. Try a larger Ollama context "
                "length or a different OLLAMA_MODEL."
            )
        return latest
