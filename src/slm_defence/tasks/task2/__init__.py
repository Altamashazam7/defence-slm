"""Passage dataset construction helpers for Task 2."""

from slm_defence.tasks.task2.passages import (
    Passage,
    build_passages,
    build_task2_dataset,
)
from slm_defence.tasks.task2.summary_dataset import (
    prepare_summary_datasets,
    validate_reference_summary,
)
from slm_defence.tasks.task2.teacher_prompts import build_teacher_prompt
from slm_defence.tasks.task2.validation import (
    PassageRejection,
    ValidationResult,
    validate_passages,
)

__all__ = [
    "Passage",
    "PassageRejection",
    "ValidationResult",
    "build_passages",
    "build_task2_dataset",
    "build_teacher_prompt",
    "prepare_summary_datasets",
    "validate_passages",
    "validate_reference_summary",
]
