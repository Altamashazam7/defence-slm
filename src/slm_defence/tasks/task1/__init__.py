"""Acronym glossary and context dataset helpers for Task 1."""

from slm_defence.tasks.task1.contexts import ContextRecord, find_contexts
from slm_defence.tasks.task1.glossary import (
    GlossaryEntry,
    build_task1_dataset,
    parse_glossary,
)

__all__ = [
    "ContextRecord",
    "GlossaryEntry",
    "build_task1_dataset",
    "find_contexts",
    "parse_glossary",
]
