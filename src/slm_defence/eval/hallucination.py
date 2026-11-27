"""First-pass source-grounding checks for generated summaries."""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

_DATE = re.compile(
    r"\b(?:"
    r"\d{4}-\d{1,2}-\d{1,2}"
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|(?:January|February|March|April|May|June|July|August|September|October|"
    r"November|December)\s+\d{1,2}(?:,?\s+\d{4})?"
    r"|\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+\d{4}"
    r"|\b(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+\d{4}"
    r")\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"(?<![\w])[-+]?\d[\d,]*(?:\.\d+)?%?(?!\w)")
_ENTITY_WORD = re.compile(r"\b(?:[A-Z][a-z]+|[A-Z]{2,})\b")
_ENTITY_CONNECTOR = re.compile(r"\s+(?:(?:of|the|and|for|&)\s+)?", re.IGNORECASE)
_SENTENCE_START_ENTITY = frozenset(
    {
        "a",
        "an",
        "and",
        "but",
        "during",
        "however",
        "in",
        "it",
        "on",
        "the",
        "this",
        "we",
    }
)
_CSV_FIELDS = (
    "doc_id",
    "hallucinated",
    "finding_count",
    "categories",
    "findings",
    "summary",
)


@dataclass(frozen=True)
class HallucinationInput:
    """Source and generated summary to audit."""

    doc_id: str
    source: str
    summary: str


@dataclass(frozen=True)
class HallucinationFinding:
    """A number, date, or named entity absent from the source."""

    category: str
    value: str


@dataclass(frozen=True)
class HallucinationResult:
    """Automated first-pass findings for one summary."""

    doc_id: str
    summary: str
    findings: tuple[HallucinationFinding, ...]

    @property
    def hallucinated(self) -> bool:
        """Return whether the checker found any unsupported item."""
        return bool(self.findings)


def check_hallucination(
    source: str,
    summary: str,
    doc_id: str = "",
) -> HallucinationResult:
    """Find summary numbers, dates, and likely named entities absent in source."""
    findings: list[HallucinationFinding] = []
    date_matches = tuple(_DATE.finditer(summary))
    for match in date_matches:
        if _normalize(match.group()) not in _normalize(source):
            findings.append(HallucinationFinding("date", match.group()))

    for match in _NUMBER.finditer(summary):
        if any(
            date_match.start() <= match.start() < date_match.end()
            for date_match in date_matches
        ):
            continue
        value = match.group()
        if _canonical_number(value) not in _source_numbers(source):
            findings.append(HallucinationFinding("number", value))

    for entity in _named_entities(summary):
        if not _contains_phrase(source, entity):
            findings.append(HallucinationFinding("named_entity", entity))

    return HallucinationResult(doc_id, summary, tuple(findings))


def audit_hallucinations(
    inputs: Iterable[HallucinationInput],
    output_path: str | Path = Path("data/test/hallucination_audit.csv"),
) -> tuple[HallucinationResult, ...]:
    """Audit summaries and write findings to a UTF-8 CSV file."""
    results = tuple(
        check_hallucination(item.source, item.summary, item.doc_id) for item in inputs
    )
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=_CSV_FIELDS)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "doc_id": result.doc_id,
                    "hallucinated": result.hallucinated,
                    "finding_count": len(result.findings),
                    "categories": "|".join(
                        sorted({finding.category for finding in result.findings})
                    ),
                    "findings": json.dumps(
                        [
                            {"category": finding.category, "value": finding.value}
                            for finding in result.findings
                        ],
                        ensure_ascii=False,
                    ),
                    "summary": result.summary,
                }
            )
    return results


def _named_entities(text: str) -> tuple[str, ...]:
    """Extract likely capitalized entity names without a model dependency."""
    matches = list(_ENTITY_WORD.finditer(text))
    entities: list[str] = []
    index = 0
    while index < len(matches):
        start = index
        end = index + 1
        while end < len(matches):
            gap = text[matches[end - 1].end() : matches[end].start()]
            if _ENTITY_CONNECTOR.fullmatch(gap) is None:
                break
            end += 1

        phrase_matches = matches[start:end]
        entity = text[phrase_matches[0].start() : phrase_matches[-1].end()]
        entity = re.sub(r"^(?:The|A|An)\s+", "", entity)
        first_token = phrase_matches[0].group().casefold()
        is_multiword = len(phrase_matches) > 1
        if (
            entity
            and (is_multiword or first_token not in _SENTENCE_START_ENTITY)
            and entity not in entities
        ):
            entities.append(entity)
        index = end
    return tuple(entities)


def _contains_phrase(source: str, phrase: str) -> bool:
    """Check for a phrase in source text using case-insensitive word boundaries."""
    words = re.findall(r"\w+", phrase.casefold())
    if not words:
        return True
    source_words = re.findall(r"\w+", source.casefold())
    phrase_size = len(words)
    return any(
        source_words[index : index + phrase_size] == words
        for index in range(len(source_words) - phrase_size + 1)
    )


def _source_numbers(source: str) -> set[str]:
    """Return canonical numeric values in source text."""
    return {_canonical_number(match.group()) for match in _NUMBER.finditer(source)}


def _canonical_number(value: str) -> str:
    """Normalize digit grouping while retaining signs, decimals, and percents."""
    return value.replace(",", "")


def _normalize(text: str) -> str:
    """Normalize case and internal whitespace for date comparison."""
    return " ".join(text.casefold().split())
