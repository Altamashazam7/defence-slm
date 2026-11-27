"""Dependency-free ROUGE metrics for Task 2 summaries."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

_TOKEN = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class RougeScores:
    """ROUGE F1 scores for one reference/candidate pair."""

    rouge1: float
    rouge2: float
    rougeL: float


@dataclass(frozen=True)
class Task2Metrics:
    """Macro-averaged ROUGE scores and per-example results."""

    count: int
    rouge1: float
    rouge2: float
    rougeL: float
    per_example: tuple[RougeScores, ...]


def rouge_n(reference: str, candidate: str, n: int = 1) -> float:
    """Return ROUGE-N F1 using case-folded word n-gram overlap."""
    if n < 1:
        raise ValueError("n must be at least 1")
    reference_ngrams = _ngram_counts(_tokens(reference), n)
    candidate_ngrams = _ngram_counts(_tokens(candidate), n)
    return _counter_f1(reference_ngrams, candidate_ngrams)


def rouge_l(reference: str, candidate: str) -> float:
    """Return ROUGE-L F1 based on the longest common subsequence."""
    reference_tokens = _tokens(reference)
    candidate_tokens = _tokens(candidate)
    if not reference_tokens and not candidate_tokens:
        return 1.0
    if not reference_tokens or not candidate_tokens:
        return 0.0

    previous = [0] * (len(candidate_tokens) + 1)
    for reference_token in reference_tokens:
        current = [0]
        for index, candidate_token in enumerate(candidate_tokens, start=1):
            if reference_token == candidate_token:
                current.append(previous[index - 1] + 1)
            else:
                current.append(max(previous[index], current[index - 1]))
        previous = current
    return _f1(
        previous[-1] / len(reference_tokens),
        previous[-1] / len(candidate_tokens),
    )


def score_summary(reference: str, candidate: str) -> RougeScores:
    """Calculate ROUGE-1, ROUGE-2, and ROUGE-L F1 for one summary."""
    return RougeScores(
        rouge1=rouge_n(reference, candidate, 1),
        rouge2=rouge_n(reference, candidate, 2),
        rougeL=rouge_l(reference, candidate),
    )


def evaluate_task2(
    references: Sequence[str],
    candidates: Sequence[str],
) -> Task2Metrics:
    """Return macro-averaged ROUGE scores for paired summaries."""
    if len(references) != len(candidates):
        raise ValueError("references and candidates must have equal lengths")
    per_example = tuple(
        score_summary(reference, candidate)
        for reference, candidate in zip(references, candidates, strict=True)
    )
    count = len(per_example)
    if not count:
        return Task2Metrics(0, 0.0, 0.0, 0.0, ())
    return Task2Metrics(
        count=count,
        rouge1=sum(score.rouge1 for score in per_example) / count,
        rouge2=sum(score.rouge2 for score in per_example) / count,
        rougeL=sum(score.rougeL for score in per_example) / count,
        per_example=per_example,
    )


def _tokens(text: str) -> tuple[str, ...]:
    """Tokenize text into case-folded words."""
    return tuple(token.casefold() for token in _TOKEN.findall(text))


def _ngram_counts(tokens: Sequence[str], n: int) -> Counter[tuple[str, ...]]:
    """Count contiguous token n-grams."""
    return Counter(
        tuple(tokens[index : index + n]) for index in range(len(tokens) - n + 1)
    )


def _counter_f1(
    reference: Counter[tuple[str, ...]],
    candidate: Counter[tuple[str, ...]],
) -> float:
    """Calculate F1 from two multiset n-gram counts."""
    overlap = sum((reference & candidate).values())
    reference_count = sum(reference.values())
    candidate_count = sum(candidate.values())
    if not reference_count and not candidate_count:
        return 1.0
    if not reference_count or not candidate_count:
        return 0.0
    return _f1(overlap / reference_count, overlap / candidate_count)


def _f1(recall: float, precision: float) -> float:
    """Return harmonic mean, including the zero-overlap case."""
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0
