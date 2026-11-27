"""Prompt builders for supervised defence-domain tasks."""

from __future__ import annotations


def build_task1_prompt(context: str, term: str) -> str:
    """Build the acronym expansion prompt in the Stage 7 task format."""
    context = _required_text(context, "context")
    term = _required_text(term, "term")
    return f"<task:acronym>\ncontext: {context}\nterm: {term}\nanswer:"


def build_task2_prompt(text: str) -> str:
    """Build the summarisation prompt in the Stage 7 task format."""
    text = _required_text(text, "text")
    return f"<task:summarise>\ntext: {text}\nsummary:"


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()
