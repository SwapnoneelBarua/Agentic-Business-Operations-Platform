"""Workflow status display component."""

from __future__ import annotations

import streamlit as st


def render_workflow_steps(steps: list[dict]) -> None:
    """Display agent execution steps with status colours."""
    for step in steps:
        label = f"{step['step']} — {step['status']}"
        detail = step.get("detail", "")
        if step["status"] == "completed":
            st.success(f"{label}: {detail}")
        elif step["status"] == "failed":
            st.error(f"{label}: {detail}")
        else:
            st.warning(f"{label}: {detail}")
