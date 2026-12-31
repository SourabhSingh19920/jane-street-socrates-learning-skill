import streamlit as st

from socrates.core.models import LEVELS, PlanRequest


def render_request_form() -> PlanRequest | None:
    with st.form("request"):
        topic = st.text_input(
            "Skill to teach", placeholder="Dynamic programming in Python", max_chars=200
        )
        goal = st.text_area(
            "Goal (optional)",
            placeholder="Solve interview problems without looking at solutions",
            max_chars=1000,
            height=80,
        )
        left, middle, right = st.columns(3)
        current = left.selectbox("Current level", list(LEVELS), index=1, format_func=_level)
        target = middle.selectbox("Target level", [3, 4, 5], index=1, format_func=_level)
        hours = right.number_input("Hours per week", min_value=1, max_value=40, value=6)
        submitted = st.form_submit_button("Create teaching plan", type="primary")
    if not submitted:
        return None
    if not topic.strip():
        st.error("Enter the skill you want to teach.")
        return None
    if current >= target:
        st.error("Choose a target level above the current level.")
        return None
    return PlanRequest(
        topic=topic.strip(),
        goal=goal.strip(),
        current_level=current,
        target_level=target,
        weekly_hours=int(hours),
    )


def _level(level: int) -> str:
    return f"{level} - {LEVELS[level]}"
