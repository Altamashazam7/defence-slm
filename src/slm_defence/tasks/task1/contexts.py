"""Extract source sentences that contain glossary terms."""

from __future__ import annotations

import csv
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from slm_defence.tasks.task1.glossary import GlossaryEntry

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'(])")
_SENTENCE_END = re.compile(r"[.!?][\"'”’\)\]]*$")
_GLOSSARY_START = re.compile(r"\bAppendix\s+T\s+GLOSSARY\b", re.IGNORECASE)
_GLOSSARY_END = re.compile(r"\bCHAPTER\s+(?:III|3)\b", re.IGNORECASE)
_CONTEXT_FIELDS = ("term", "context", "expansion", "doc_id")


@dataclass(frozen=True)
class ContextRecord:
    """A sentence from a source document containing a glossary term."""

    term: str
    context: str
    expansion: str
    doc_id: str

    def to_dict(self) -> dict[str, str]:
        """Return the context record as CSV/JSON-compatible values."""
        return {
            "term": self.term,
            "context": self.context,
            "expansion": self.expansion,
            "doc_id": self.doc_id,
        }


def find_contexts(
    documents: Mapping[str, str],
    entries: Sequence[GlossaryEntry],
) -> tuple[ContextRecord, ...]:
    """Find real sentence contexts for each glossary term in each document."""
    records: list[ContextRecord] = []
    seen: set[tuple[str, str, str]] = set()

    for doc_id, text in sorted(documents.items()):
        sentences = _split_sentences(text)
        for entry in entries:
            term_pattern = re.compile(
                rf"(?<!\w){re.escape(entry.term)}(?!\w)",
                re.IGNORECASE,
            )
            for sentence in sentences:
                if term_pattern.search(sentence) is None:
                    continue
                identity = (doc_id, entry.term, sentence)
                if identity in seen:
                    continue
                seen.add(identity)
                records.append(
                    ContextRecord(
                        term=entry.term,
                        context=sentence,
                        expansion=entry.expansion,
                        doc_id=doc_id,
                    )
                )
    return tuple(records)


def write_contexts_csv(
    records: Sequence[ContextRecord],
    output_path: str | Path = Path("data/interim/task1_contexts.csv"),
) -> Path:
    """Write extracted term contexts to a UTF-8 CSV file."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=_CONTEXT_FIELDS)
        writer.writeheader()
        writer.writerows(record.to_dict() for record in records)
    return destination


def _split_sentences(text: str) -> tuple[str, ...]:
    """Split extracted text into source-derived sentences by paragraph."""
    sentences: list[str] = []
    glossary_starts = list(_GLOSSARY_START.finditer(text))
    if glossary_starts:
        glossary_start = glossary_starts[-1]
        glossary_end = _GLOSSARY_END.search(text, glossary_start.end())
        if glossary_end:
            text = text[: glossary_start.start()] + text[glossary_end.end() :]

    for paragraph in re.split(r"\n\s*\n", text):
        normalized_paragraph = " ".join(paragraph.split())
        for sentence in _SENTENCE_BOUNDARY.split(normalized_paragraph):
            cleaned = sentence.strip()
            if cleaned and _SENTENCE_END.search(cleaned):
                sentences.append(cleaned)
    return tuple(sentences)
