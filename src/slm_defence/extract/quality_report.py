"""Text cleanup, quality reporting, and extraction output helpers."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

_PAGE_NUMBER = re.compile(
    r"^\s*(?:page\s+)?\d+(?:\s*(?:of|/)\s*\d+)?\s*$",
    re.IGNORECASE,
)
_HYPHENATED_LINE_BREAK = re.compile(r"(?<=\w)-[ \t]*\r?\n[ \t]*(?=\w)")
_WHITESPACE = re.compile(r"[ \t\f\v]+")


@dataclass(frozen=True)
class CleanedText:
    """Cleaned document text and the measurements used in its quality report."""

    text: str
    characters_kept: int
    characters_removed: int
    suspected_garbled_pages: tuple[int, ...]
    tables_detected: bool


@dataclass(frozen=True)
class QualityReport:
    """Quality information recorded for one extracted document."""

    doc_id: str
    source_file: str
    characters_kept: int
    characters_removed: int
    suspected_garbled_pages: tuple[int, ...]
    num_pages: int
    extractor_used: str
    tables_detected: bool = False

    def to_dict(self) -> dict[str, object]:
        """Return the report in a JSON-compatible dictionary."""
        return {
            "doc_id": self.doc_id,
            "source_file": self.source_file,
            "characters_kept": self.characters_kept,
            "characters_removed": self.characters_removed,
            "suspected_garbled_pages": list(self.suspected_garbled_pages),
            "num_pages": self.num_pages,
            "extractor_used": self.extractor_used,
            "tables_detected": self.tables_detected,
        }


def clean_pages(
    pages: Sequence[str],
    table_pages: Sequence[bool] | None = None,
) -> CleanedText:
    """Remove repeated page furniture and normalize extracted page text."""
    if table_pages is not None and len(table_pages) != len(pages):
        raise ValueError("table_pages must have one value for each page")

    garbled_pages = tuple(
        index
        for index, page in enumerate(pages, start=1)
        if _contains_garbled_characters(page)
    )
    headers, footers = _find_repeated_edge_lines(pages)
    cleaned_pages = [
        _clean_page(page, index, headers, footers) for index, page in enumerate(pages)
    ]
    text = "\n\n".join(page for page in cleaned_pages if page)
    raw_characters = sum(len(page) for page in pages)
    characters_kept = len(text)

    return CleanedText(
        text=text,
        characters_kept=characters_kept,
        characters_removed=max(raw_characters - characters_kept, 0),
        suspected_garbled_pages=garbled_pages,
        tables_detected=any(table_pages) if table_pages is not None else False,
    )


def create_quality_report(
    doc_id: str,
    source_file: str,
    pages: Sequence[str],
    cleaned: CleanedText,
    extractor_used: str,
) -> QualityReport:
    """Build report metadata from the extracted pages and cleaned text."""
    return QualityReport(
        doc_id=doc_id,
        source_file=source_file,
        characters_kept=cleaned.characters_kept,
        characters_removed=cleaned.characters_removed,
        suspected_garbled_pages=cleaned.suspected_garbled_pages,
        num_pages=len(pages),
        extractor_used=extractor_used,
        tables_detected=cleaned.tables_detected,
    )


def write_outputs(
    doc_id: str,
    text: str,
    report: QualityReport,
    output_dir: str | Path = Path("data/interim"),
) -> tuple[Path, Path]:
    """Write extracted text and its JSON quality report to the interim directory."""
    _validate_doc_id(doc_id)
    if report.doc_id != doc_id:
        raise ValueError("doc_id must match the quality report")

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    text_path = destination / f"{doc_id}.txt"
    report_path = destination / f"{doc_id}.json"
    text_path.write_text(text, encoding="utf-8")
    report_path.write_text(
        json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return text_path, report_path


def _validate_doc_id(doc_id: str) -> None:
    """Reject document identifiers that could write outside the output directory."""
    if not doc_id or doc_id in {".", ".."} or "/" in doc_id or "\\" in doc_id:
        raise ValueError("doc_id must be a non-empty filename component")


def _contains_garbled_characters(text: str) -> bool:
    """Identify common replacement and unexpected control characters."""
    return "\ufffd" in text or any(
        ord(character) < 32 and character not in "\n\r\t\f" for character in text
    )


def _find_repeated_edge_lines(
    pages: Sequence[str],
) -> tuple[set[str], set[str]]:
    """Find normalized first and last non-empty lines repeated across pages."""
    header_pages: dict[str, set[int]] = {}
    footer_pages: dict[str, set[int]] = {}

    for page_index, page in enumerate(pages):
        lines = [line.strip() for line in page.splitlines() if line.strip()]
        if not lines:
            continue
        if not _is_page_number(lines[0]):
            header_pages.setdefault(_normalize_edge_line(lines[0]), set()).add(
                page_index
            )
        if not _is_page_number(lines[-1]):
            footer_pages.setdefault(_normalize_edge_line(lines[-1]), set()).add(
                page_index
            )

    headers = {line for line, seen_pages in header_pages.items() if len(seen_pages) > 1}
    footers = {line for line, seen_pages in footer_pages.items() if len(seen_pages) > 1}
    return headers, footers


def _normalize_edge_line(line: str) -> str:
    """Normalize an edge line for repeated-header and footer comparisons."""
    return " ".join(line.split()).casefold()


def _is_page_number(line: str) -> bool:
    """Return whether a line contains only a common page-number format."""
    return _PAGE_NUMBER.fullmatch(line) is not None


def _clean_page(
    page: str,
    page_index: int,
    repeated_headers: set[str],
    repeated_footers: set[str],
) -> str:
    """Clean one page while retaining blank-line paragraph boundaries."""
    repaired = _HYPHENATED_LINE_BREAK.sub("", page.replace("\r\n", "\n"))
    lines = repaired.replace("\r", "\n").splitlines()
    non_empty_indices = [index for index, line in enumerate(lines) if line.strip()]
    first_non_empty = non_empty_indices[0] if non_empty_indices else -1
    last_non_empty = non_empty_indices[-1] if non_empty_indices else -1
    paragraphs: list[str] = []
    current_lines: list[str] = []

    def finish_paragraph() -> None:
        """Append the current paragraph and reset its collected lines."""
        if current_lines:
            paragraphs.append(" ".join(current_lines))
            current_lines.clear()

    for index, line in enumerate(lines):
        stripped = line.strip()
        normalized = _normalize_edge_line(stripped)
        if (
            index == first_non_empty
            and normalized in repeated_headers
            or index == last_non_empty
            and normalized in repeated_footers
        ):
            continue
        if not stripped or _is_page_number(stripped):
            finish_paragraph()
            continue
        current_lines.append(_WHITESPACE.sub(" ", stripped))

    finish_paragraph()
    return "\n\n".join(paragraphs)
