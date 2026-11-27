"""Passage dataset construction helpers for Task 2."""

from slm_defence.tasks.task2.passages import (
    Passage,
    build_passages,
    build_task2_dataset,
)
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
    "validate_passages",
]
