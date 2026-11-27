"""Tests for Task 2 ROUGE evaluation metrics."""

import pytest

from slm_defence.eval.task2_metrics import (
    evaluate_task2,
    rouge_l,
    rouge_n,
    score_summary,
)


def test_rouge_scores_perfect_match() -> None:
    """Identical summaries score one for all three ROUGE variants."""
    scores = score_summary(
        "A defence report has three sections.", "A defence report has three sections."
    )

    assert scores.rouge1 == 1.0
    assert scores.rouge2 == 1.0
    assert scores.rougeL == 1.0


def test_rouge_n_uses_multiset_ngram_overlap() -> None:
    """ROUGE-1 and ROUGE-2 reward shared unigram and bigram sequences."""
    assert rouge_n("a b c", "a b x", n=1) == pytest.approx(2 / 3)
    assert rouge_n("a b c", "a b x", n=2) == pytest.approx(0.5)


def test_rouge_l_uses_ordered_subsequence() -> None:
    """ROUGE-L penalizes reordered words even when all words overlap."""
    assert rouge_l("alpha beta gamma", "alpha gamma beta") == pytest.approx(2 / 3)


def test_task2_averages_paired_scores() -> None:
    """The aggregate scores are macro averages over each reference pair."""
    result = evaluate_task2(
        ["one two", "one two"],
        ["one two", "one three"],
    )

    assert result.count == 2
    assert result.rouge1 == pytest.approx(0.75)
    assert result.rouge2 == pytest.approx(0.5)
    assert len(result.per_example) == 2


def test_task2_empty_inputs_and_length_validation() -> None:
    """No examples return zero scores and mismatched pairs raise an error."""
    assert evaluate_task2([], []).rouge1 == 0.0
    with pytest.raises(ValueError, match="equal lengths"):
        evaluate_task2(["reference"], [])
