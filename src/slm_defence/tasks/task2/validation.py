"""Validation and duplicate removal for constructed passages."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from slm_defence.tasks.task2.passages import Passage

RejectionReason = Literal[
    "empty",
    "under_minimum",
    "over_maximum",
    "duplicate_text",
]


@dataclass(frozen=True)
class PassageRejection:
    """A passage rejected by validation with a concise reason."""

    passage_id: str
    doc_id: str
    reason: RejectionReason


@dataclass(frozen=True)
class ValidationResult:
    """Accepted passages and validation rejections from one validation run."""

    accepted: tuple[Passage, ...]
    rejected: tuple[PassageRejection, ...]


def validate_passages(
    passages: Iterable[Passage],
    minimum_words: int = 500,
    maximum_words: int = 1500,
) -> ValidationResult:
    """Reject empty, out-of-range, and duplicate passage text."""
    if minimum_words < 1 or maximum_words < minimum_words:
        raise ValueError("word limits must satisfy 1 <= minimum_words <= maximum_words")

    accepted: list[Passage] = []
    rejected: list[PassageRejection] = []
    seen_text: set[str] = set()

    for passage in passages:
        normalized_text = " ".join(passage.source_text.split())
        if not normalized_text:
            reason: RejectionReason = "empty"
        elif passage.word_count < minimum_words:
            reason = "under_minimum"
        elif passage.word_count > maximum_words:
            reason = "over_maximum"
        elif normalized_text in seen_text:
            reason = "duplicate_text"
        else:
            seen_text.add(normalized_text)
            accepted.append(passage)
            continue

        rejected.append(
            PassageRejection(
                passage_id=passage.passage_id,
                doc_id=passage.doc_id,
                reason=reason,
            )
        )

    return ValidationResult(tuple(accepted), tuple(rejected))
