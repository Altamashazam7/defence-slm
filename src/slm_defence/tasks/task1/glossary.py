"""Parse acronym definitions from DAP text and write a glossary CSV."""

from __future__ import annotations

import csv
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from slm_defence.tasks.task1.normalize import normalize_exact

_TERM_TOKEN = re.compile(r"[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)*|&")
_GLOSSARY_START = re.compile(r"\bAppendix\s+T\s+GLOSSARY\b", re.IGNORECASE)
_GLOSSARY_END = re.compile(r"\bCHAPTER\s+(?:III|3)\b", re.IGNORECASE)
_INLINE_DEFINITION = re.compile(
    r"\b(?P<expansion>(?:[A-Z][A-Za-z&/'-]*|of|for|and|&)"
    r"(?:\s+(?:[A-Z][A-Za-z&/'-]*|of|for|and|&)){1,5})"
    r"\s*\((?P<term>[A-Z][A-Za-z0-9-]{1,12})\)"
)
_L1_DEFINITION = re.compile(
    r"\b(?P<expansion>lowest(?:\s+(?:acceptable\s+)?(?:bidder|offer))?)"
    r"\s+\(L1\)",
    re.IGNORECASE,
)
_AMBIGUOUS_TERMS = ("QR", "AoN", "GSQR", "L1", "RFI", "ToT", "IDDM")
_AMBIGUOUS_KEYS = frozenset(normalize_exact(term) for term in _AMBIGUOUS_TERMS)
_CSV_FIELDS = (
    "term",
    "expansion",
    "meaning",
    "source",
    "doc_id",
    "ambiguous",
    "civilian_meaning",
)


@dataclass(frozen=True)
class GlossaryEntry:
    """A source-grounded acronym entry with optional ambiguity information."""

    term: str
    expansion: str
    meaning: str
    source: str
    doc_id: str
    ambiguous: bool
    civilian_meaning: str

    def to_dict(self) -> dict[str, str | bool]:
        """Return the glossary entry as CSV/JSON-compatible values."""
        return {
            "term": self.term,
            "expansion": self.expansion,
            "meaning": self.meaning,
            "source": self.source,
            "doc_id": self.doc_id,
            "ambiguous": self.ambiguous,
            "civilian_meaning": self.civilian_meaning,
        }


def parse_glossary(
    text: str,
    doc_id: str,
    source: str = "DAP 2020",
    civilian_meanings: Mapping[str, str] | None = None,
) -> tuple[GlossaryEntry, ...]:
    """Parse glossary-table pairs and explicit acronym definitions from DAP text.

    Civilian meanings are supplied by the caller when verified; missing values
    remain empty rather than being inferred from outside the source document.
    """
    civilian_meanings = civilian_meanings or {}
    civilian_by_normalized_term = {
        normalize_exact(term): meaning for term, meaning in civilian_meanings.items()
    }
    definitions = _parse_glossary_section(text)
    known_terms = {normalize_exact(term) for term in definitions}
    for term, expansion in _parse_inline_definitions(text).items():
        normalized_term = normalize_exact(term)
        if normalized_term not in known_terms:
            definitions[term] = expansion
            known_terms.add(normalized_term)

    for term in _AMBIGUOUS_TERMS:
        normalized_term = normalize_exact(term)
        if _contains_term(text, term) and normalized_term not in known_terms:
            definitions.setdefault(term, "")
            known_terms.add(normalized_term)

    entries = [
        GlossaryEntry(
            term=term,
            expansion=expansion,
            meaning=expansion,
            source=source,
            doc_id=doc_id,
            ambiguous=normalize_exact(term) in _AMBIGUOUS_KEYS,
            civilian_meaning=civilian_by_normalized_term.get(normalize_exact(term), ""),
        )
        for term, expansion in definitions.items()
    ]
    return tuple(sorted(entries, key=lambda entry: normalize_exact(entry.term)))


def write_glossary_csv(
    entries: Sequence[GlossaryEntry],
    output_path: str | Path = Path("data/interim/task1_glossary.csv"),
) -> Path:
    """Write glossary entries with ambiguity fields to a UTF-8 CSV file."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=_CSV_FIELDS)
        writer.writeheader()
        writer.writerows(entry.to_dict() for entry in entries)
    return destination


def build_task1_dataset(
    dap_text_path: str | Path = Path("data/interim/dap2020.pdf.txt"),
    doc_id: str = "dap2020.pdf",
    source: str = "DAP 2020",
    glossary_path: str | Path = Path("data/interim/task1_glossary.csv"),
    contexts_path: str | Path = Path("data/interim/task1_contexts.csv"),
    civilian_meanings: Mapping[str, str] | None = None,
) -> tuple[GlossaryEntry, ...]:
    """Parse extracted DAP text and write glossary and context datasets."""
    from slm_defence.tasks.task1.contexts import find_contexts, write_contexts_csv

    text = Path(dap_text_path).read_text(encoding="utf-8")
    entries = parse_glossary(
        text,
        doc_id=doc_id,
        source=source,
        civilian_meanings=civilian_meanings,
    )
    write_glossary_csv(entries, glossary_path)
    contexts = find_contexts({doc_id: text}, entries)
    write_contexts_csv(contexts, contexts_path)
    return entries


def _parse_glossary_section(text: str) -> dict[str, str]:
    """Parse alternating acronym and definition tokens in Appendix T."""
    starts = list(_GLOSSARY_START.finditer(text))
    if starts:
        section_start = starts[-1].end()
    else:
        headings = list(re.finditer(r"\bGLOSSARY\b", text, re.IGNORECASE))
        if not headings:
            return {}
        section_start = headings[-1].end()

    section_end_match = _GLOSSARY_END.search(text, section_start)
    section = text[
        section_start : section_end_match.start() if section_end_match else len(text)
    ]
    tokens = _TERM_TOKEN.findall(section)
    terms = [index for index, token in enumerate(tokens) if _looks_like_acronym(token)]
    definitions: dict[str, str] = {}
    for position, term_index in enumerate(terms):
        next_term_index = (
            terms[position + 1] if position + 1 < len(terms) else len(tokens)
        )
        expansion_tokens = tokens[term_index + 1 : next_term_index]
        expansion = " ".join(expansion_tokens).strip()
        if expansion and len(expansion_tokens) <= 14:
            definitions.setdefault(tokens[term_index], expansion)
    return definitions


def _parse_inline_definitions(text: str) -> dict[str, str]:
    """Find explicit expansion-before-acronym forms in running text."""
    definitions: dict[str, str] = {}
    fragments = re.split(r"[\r\n]+|(?<=[.!?])\s+", text)
    for fragment in fragments:
        for match in _INLINE_DEFINITION.finditer(fragment):
            term = match.group("term")
            if (
                not _looks_like_acronym(term)
                or normalize_exact(term) not in _AMBIGUOUS_KEYS
            ):
                continue
            expansion = match.group("expansion").strip()
            words = expansion.split()
            if words and words[0].casefold() in {"a", "an", "the"}:
                expansion = " ".join(words[1:])
            if expansion:
                definitions.setdefault(term, expansion)

    for match in _L1_DEFINITION.finditer(text):
        expansion = match.group("expansion").strip()
        current_expansion = definitions.get("L1", "")
        if len(expansion.split()) > len(current_expansion.split()):
            definitions["L1"] = expansion
    return definitions


def _looks_like_acronym(token: str) -> bool:
    """Return whether a token has acronym-like capitalization or digits."""
    letters = [character for character in token if character.isalpha()]
    uppercase_count = sum(character.isupper() for character in letters)
    return len(letters) >= 2 and uppercase_count >= 2


def _contains_term(text: str, term: str) -> bool:
    """Check that an acronym occurs as a whole token in source text."""
    return (
        re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.IGNORECASE) is not None
    )
