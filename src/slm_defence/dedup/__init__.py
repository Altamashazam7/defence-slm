"""Exact and near-duplicate detection for extracted documents."""

from slm_defence.dedup.dedup import (
    DuplicateReport,
    ExactDuplicate,
    NearDuplicate,
    detect_duplicates,
)

__all__ = [
    "DuplicateReport",
    "ExactDuplicate",
    "NearDuplicate",
    "detect_duplicates",
]
