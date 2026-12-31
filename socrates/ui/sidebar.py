import streamlit as st

from socrates.config import Settings
from socrates.core.models import TeachingPlan
from socrates.services.repository import PlanRepository


def render_sidebar(settings: Settings, repository: PlanRepository) -> None:
    with st.sidebar:
        st.header("Ollama")
        st.markdown(f"**Model:** `{settings.model or 'not set'}`")
        st.markdown(f"**Server:** `{settings.ollama_url}`")
        st.caption("Change these in the .env file.")
        st.header("Saved plans")
        plans = repository.list()
        if not plans:
            st.caption("Plans you create are saved here.")
        for plan in plans:
            _plan_button(plan)


def _plan_button(plan: TeachingPlan) -> None:
    label = f"{plan.skill_map.topic} · {plan.created_at.astimezone():%d %b %H:%M}"
    if st.button(label, key=f"open-{plan.id}", width="stretch"):
        st.session_state.plan = plan
