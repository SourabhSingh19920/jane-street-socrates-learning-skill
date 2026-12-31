import openai
import streamlit as st

from socrates.config import ROOT, Settings, load_settings
from socrates.core.errors import PlanningError
from socrates.core.models import PlanRequest, TeachingPlan
from socrates.llm.gateway import OllamaGateway
from socrates.llm.skill import load_skill
from socrates.research.browser import BrowserSearch
from socrates.services.pipeline import PlanningPipeline
from socrates.services.repository import PlanRepository
from socrates.ui.plan_view import render_plan
from socrates.ui.request_form import render_request_form
from socrates.ui.sidebar import render_sidebar


def create_plan(settings: Settings, request: PlanRequest) -> TeachingPlan:
    client = openai.OpenAI(
        base_url=settings.ollama_url, api_key="ollama", timeout=900, max_retries=1
    )
    bar = st.progress(0.0, "Starting")
    try:
        with BrowserSearch(ROOT) as search:
            pipeline = PlanningPipeline(
                OllamaGateway(client, settings.model),
                load_skill(settings.skill_path),
                search,
                settings.max_workers,
            )
            return pipeline.run(request, lambda share, label: bar.progress(share, label))
    finally:
        bar.empty()


def describe_error(error: Exception, settings: Settings) -> str:
    if isinstance(error, openai.APITimeoutError):
        return "Ollama took too long to answer. Try a smaller model in OLLAMA_MODEL."
    if isinstance(error, openai.APIConnectionError):
        return f"Ollama could not be reached at {settings.ollama_url}. Start it or check OLLAMA_BASE_URL."
    if isinstance(error, openai.NotFoundError):
        return f"Ollama does not have {settings.model}. Run: ollama pull {settings.model}"
    if isinstance(error, openai.BadRequestError) and "context size" in str(error):
        return (
            "The request is larger than Ollama's context window. Set OLLAMA_CONTEXT_LENGTH=16384 "
            "for the Ollama server and restart it. The README has the steps."
        )
    return str(error)


def main() -> None:
    st.set_page_config(page_title="Socrates Planner", page_icon=":material/school:", layout="wide")
    settings = load_settings()
    repository = PlanRepository(settings.plans_dir)
    st.title("Socrates Planner")
    st.write("Turn a computer science skill into a cited, question-led teaching plan.")
    request = render_request_form()
    output = st.container()
    render_sidebar(settings, repository)
    with output:
        if request and not settings.model:
            st.error("Set OLLAMA_MODEL in the .env file.")
        elif request:
            try:
                plan = create_plan(settings, request)
                repository.save(plan)
                st.session_state.plan = plan
                st.rerun()
            except (PlanningError, openai.OpenAIError) as error:
                st.error(describe_error(error, settings))
        if "plan" in st.session_state:
            render_plan(st.session_state.plan)


main()
