import httpx2
import openai
import pytest
from streamlit.testing.v1 import AppTest

from socrates import config
from socrates.research.browser import BrowserSearch
from socrates.services.repository import PlanRepository
from tests.fakes import FakeOllama, search


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "load_dotenv", lambda *_, **__: None)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://ollama.test:1234")
    monkeypatch.setenv("OLLAMA_MODEL", "my-model")
    monkeypatch.setattr(BrowserSearch, "__enter__", lambda self: self)
    monkeypatch.setattr(BrowserSearch, "__exit__", lambda self, *_: None)
    monkeypatch.setattr(BrowserSearch, "__call__", lambda self, query: search(query))
    original = PlanRepository.__init__
    monkeypatch.setattr(PlanRepository, "__init__", lambda self, _: original(self, tmp_path))
    return AppTest.from_file(str(config.ROOT / "app.py"), default_timeout=30).run()


def serve(monkeypatch, handler):
    urls = []
    real = openai.OpenAI

    def respond(request):
        urls.append(str(request.url))
        return handler(request)

    def build(**options):
        options["max_retries"] = 0
        http = httpx2.Client(transport=httpx2.MockTransport(respond))
        return real(**options, http_client=http)

    monkeypatch.setattr(openai, "OpenAI", build)
    return urls


def submit(app, topic):
    app.text_input[0].set_value(topic)
    app.button[0].click().run()


def test_requires_topic_and_model(app, monkeypatch):
    app.button[0].click().run()
    assert app.error[0].value == "Enter the skill you want to teach."
    monkeypatch.setenv("OLLAMA_MODEL", "")
    submit(app, "Graphs")
    assert "OLLAMA_MODEL" in app.error[0].value


def test_uses_configured_server_and_model(app, monkeypatch):
    fake = FakeOllama()
    urls = serve(monkeypatch, fake)
    submit(app, "Dynamic programming")
    assert not app.exception and not app.error
    assert set(urls) == {"http://ollama.test:1234/v1/responses"}
    assert {r["model"] for r in fake.requests} == {"my-model"}
    assert [t.label for t in app.tabs][:3] == ["Skill map", "Content", "Schedule"]
    assert any(b.key and b.key.startswith("open-") for b in app.button)


@pytest.mark.parametrize(
    ("status", "message", "expected"),
    [
        (404, "model not found", "ollama pull my-model"),
        (400, "exceeds the available context size", "OLLAMA_CONTEXT_LENGTH"),
    ],
)
def test_explains_server_errors(app, monkeypatch, status, message, expected):
    body = {"error": {"message": message}}
    serve(monkeypatch, lambda request: httpx2.Response(status, json=body))
    submit(app, "Graphs")
    assert expected in app.error[0].value
