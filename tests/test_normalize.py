"""Tests for exact-match text normalization."""

from slm_defence.tasks.task1.normalize import normalize_exact


def test_normalize_exact_lowercases_and_trims_whitespace() -> None:
    """Case and surrounding or repeated whitespace do not affect a match."""
    assert normalize_exact("  Acceptance   OF Necessity  ") == "acceptance of necessity"


def test_normalize_exact_unifies_hyphens_and_punctuation() -> None:
    """Unicode hyphens and punctuation normalize consistently."""
    assert normalize_exact("Buy–Indian, IDDM!") == normalize_exact("buy-indian iddm")
