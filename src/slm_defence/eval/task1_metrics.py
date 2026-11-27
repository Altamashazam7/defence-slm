"""Evaluation metrics for glossary and acronym expansion."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from slm_defence.tasks.task1.normalize import normalize_exact


@dataclass(frozen=True)
class Task1Example:
    """One expected and predicted term expansion."""

    term: str
    expected: str
    predicted: str
    ambiguous: bool = False


@dataclass(frozen=True)
class TermMetrics:
    """Exact-match counts and score for one glossary term."""

    total: int
    correct: int
    exact_match: float


@dataclass(frozen=True)
class Task1Metrics:
    """Aggregate Task 1 scores and per-term exact-match breakdown."""

    total: int
    correct: int
    exact_match: float
    ambiguous_total: int
    ambiguous_correct: int
    ambiguous_exact_match: float | None
    per_term: dict[str, TermMetrics]


def exact_match(references: Sequence[str], predictions: Sequence[str]) -> float:
    """Return normalized exact-match accuracy for paired strings."""
    _validate_pair_lengths(references, predictions)
    if not references:
        return 0.0
    correct = sum(
        normalize_exact(reference) == normalize_exact(prediction)
        for reference, prediction in zip(references, predictions, strict=True)
    )
    return correct / len(references)


def evaluate_task1(examples: Sequence[Task1Example]) -> Task1Metrics:
    """Calculate overall, ambiguous-subset, and per-term exact match."""
    correct_examples = [
        normalize_exact(example.expected) == normalize_exact(example.predicted)
        for example in examples
    ]
    ambiguous_results = [
        correct
        for example, correct in zip(examples, correct_examples, strict=True)
        if example.ambiguous
    ]
    grouped: dict[str, list[bool]] = defaultdict(list)
    for example, correct in zip(examples, correct_examples, strict=True):
        grouped[example.term].append(correct)

    per_term = {
        term: _term_metrics(results)
        for term, results in sorted(
            grouped.items(),
            key=lambda item: (item[0].casefold(), item[0]),
        )
    }
    return Task1Metrics(
        total=len(examples),
        correct=sum(correct_examples),
        exact_match=_score(correct_examples),
        ambiguous_total=len(ambiguous_results),
        ambiguous_correct=sum(ambiguous_results),
        ambiguous_exact_match=(
            _score(ambiguous_results) if ambiguous_results else None
        ),
        per_term=per_term,
    )


def _term_metrics(results: Sequence[bool]) -> TermMetrics:
    """Build per-term counts and exact-match accuracy."""
    correct = sum(results)
    return TermMetrics(
        total=len(results),
        correct=correct,
        exact_match=correct / len(results) if results else 0.0,
    )


def _score(results: Sequence[bool]) -> float:
    """Return accuracy for a non-empty or empty collection of booleans."""
    return sum(results) / len(results) if results else 0.0


def _validate_pair_lengths(
    references: Sequence[str],
    predictions: Sequence[str],
) -> None:
    """Require one prediction for every reference."""
    if len(references) != len(predictions):
        raise ValueError("references and predictions must have equal lengths")
