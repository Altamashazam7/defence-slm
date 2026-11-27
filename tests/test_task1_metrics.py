"""Tests for Task 1 evaluation metrics."""

import pytest

from slm_defence.eval.task1_metrics import (
    Task1Example,
    evaluate_task1,
    exact_match,
)


def test_task1_exact_match_and_ambiguous_subset() -> None:
    """Scores include normalized exact match and the ambiguous-only subset."""
    examples = [
        Task1Example(
            "AMC", "Annual Maintenance Contract", "annual maintenance contract"
        ),
        Task1Example("AoN", "Acceptance of Necessity", "Acceptance of Need", True),
        Task1Example("QR", "Quick Reaction", "Quick Reaction", True),
    ]

    metrics = evaluate_task1(examples)

    assert metrics.total == 3
    assert metrics.correct == 2
    assert metrics.exact_match == pytest.approx(2 / 3)
    assert metrics.ambiguous_total == 2
    assert metrics.ambiguous_correct == 1
    assert metrics.ambiguous_exact_match == pytest.approx(0.5)


def test_task1_per_term_breakdown() -> None:
    """Repeated examples are aggregated separately for each term."""
    metrics = evaluate_task1(
        [
            Task1Example("AMC", "Annual Maintenance Contract", "wrong"),
            Task1Example(
                "AMC", "Annual Maintenance Contract", "Annual Maintenance Contract"
            ),
            Task1Example(
                "AoN", "Acceptance of Necessity", "Acceptance of Necessity", True
            ),
        ]
    )

    assert metrics.per_term["AMC"].total == 2
    assert metrics.per_term["AMC"].correct == 1
    assert metrics.per_term["AMC"].exact_match == 0.5
    assert metrics.per_term["AoN"].exact_match == 1.0


def test_exact_match_checks_pair_count_and_empty_input() -> None:
    """Empty evaluation has zero score and mismatched pairs are rejected."""
    assert exact_match([], []) == 0.0
    with pytest.raises(ValueError, match="equal lengths"):
        exact_match(["expected"], [])


def test_ambiguous_score_is_none_when_no_ambiguous_examples() -> None:
    """An absent ambiguous subset is distinguished from a zero score."""
    metrics = evaluate_task1([Task1Example("AMC", "Expansion", "Expansion")])

    assert metrics.ambiguous_total == 0
    assert metrics.ambiguous_exact_match is None
