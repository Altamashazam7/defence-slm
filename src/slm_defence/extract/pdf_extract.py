"""PDF text extraction using PyMuPDF with a pdfplumber fallback."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from slm_defence.extract.quality_report import (
    QualityReport,
    clean_pages,
    create_quality_report,
    write_outputs,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class PdfQualityReport(QualityReport):
    """Quality report with page-level PDF extraction statistics."""

    pages_successful: int
    pages_failed: int

    def to_dict(self) -> dict[str, object]:
        """Return the report with PDF-specific extraction statistics."""
        report = super().to_dict()
        report["pages_successful"] = self.pages_successful
        report["pages_failed"] = self.pages_failed
        return report


def extract_pdf(
    source_file: str | Path,
    doc_id: str,
    output_dir: str | Path = Path("data/interim"),
) -> PdfQualityReport:
    """Extract a PDF, clean its page text, and write text and JSON outputs."""
    source_path = Path(source_file)

    try:
        pages, table_pages, pages_successful, pages_failed = _extract_with_pymupdf(
            source_path
        )
        extractor_used = "pymupdf"
    except Exception as error:  # noqa: BLE001
        _LOGGER.warning(
            "PyMuPDF could not open PDF %s; falling back to pdfplumber: %s",
            source_path,
            error,
        )
        pages, table_pages, pages_successful, pages_failed = _extract_with_pdfplumber(
            source_path
        )
        extractor_used = "pdfplumber"

    cleaned = clean_pages(pages, table_pages)
    base_report = create_quality_report(
        doc_id=doc_id,
        source_file=str(source_path),
        pages=pages,
        cleaned=cleaned,
        extractor_used=extractor_used,
    )
    report = PdfQualityReport(
        doc_id=base_report.doc_id,
        source_file=base_report.source_file,
        characters_kept=base_report.characters_kept,
        characters_removed=base_report.characters_removed,
        suspected_garbled_pages=base_report.suspected_garbled_pages,
        num_pages=base_report.num_pages,
        extractor_used=base_report.extractor_used,
        tables_detected=base_report.tables_detected,
        pages_successful=pages_successful,
        pages_failed=pages_failed,
    )
    write_outputs(doc_id, cleaned.text, report, output_dir)
    return report


def _extract_with_pymupdf(
    source_file: Path,
) -> tuple[list[str], list[bool], int, int]:
    """Extract page text and table-presence flags with PyMuPDF."""
    import pymupdf

    page_texts: list[str] = []
    table_pages: list[bool] = []
    pages_successful = 0
    pages_failed = 0
    with pymupdf.open(str(source_file)) as document:
        for page_index in range(len(document)):
            try:
                page = document.load_page(page_index)
                page_text = page.get_text("text")
            except Exception as error:  # noqa: BLE001
                _LOGGER.warning(
                    "PyMuPDF failed to extract page %d of %s: %s",
                    page_index + 1,
                    source_file,
                    error,
                )
                try:
                    page_text = _extract_page_with_pdfplumber(
                        source_file,
                        page_index,
                    )
                    pages_successful += 1
                except Exception as fallback_error:  # noqa: BLE001
                    _LOGGER.warning(
                        "pdfplumber also failed on page %d of %s: %s",
                        page_index + 1,
                        source_file,
                        fallback_error,
                    )
                    page_text = ""
                    pages_failed += 1
            else:
                pages_successful += 1
            page_texts.append(page_text)
            table_pages.append(_page_has_tables(page_text))
    return page_texts, table_pages, pages_successful, pages_failed


def _extract_with_pdfplumber(
    source_file: Path,
) -> tuple[list[str], list[bool], int, int]:
    """Extract page text and table-presence flags with pdfplumber."""
    import pdfplumber

    page_texts: list[str] = []
    table_pages: list[bool] = []
    pages_successful = 0
    pages_failed = 0
    with pdfplumber.open(str(source_file)) as document:
        for page_index, page in enumerate(document.pages):
            try:
                page_text = page.extract_text() or ""
            except Exception as error:  # noqa: BLE001
                _LOGGER.warning(
                    "pdfplumber failed to extract page %d of %s: %s",
                    page_index + 1,
                    source_file,
                    error,
                )
                page_text = ""
                pages_failed += 1
            else:
                pages_successful += 1
            page_texts.append(page_text)
            table_pages.append(_page_has_tables(page_text))
    return page_texts, table_pages, pages_successful, pages_failed


def _extract_page_with_pdfplumber(source_file: Path, page_index: int) -> str:
    """Extract one failed PyMuPDF page with pdfplumber."""
    import pdfplumber

    with pdfplumber.open(str(source_file)) as document:
        return document.pages[page_index].extract_text() or ""


def _page_has_tables(page_text: str) -> bool:
    """Quickly flag page text with whitespace-, tab-, pipe-, or number-based rows."""
    for line in page_text.splitlines():
        stripped_line = line.strip()
        if not stripped_line:
            continue
        columns = re.split(r"\s{2,}|\t+|\s*\|\s*", stripped_line)
        if len(columns) > 1:
            return True
        numbers = re.findall(
            r"(?<!\w)[+-]?\(?\d[\d,]*(?:\.\d+)?%?\)?(?!\w)",
            stripped_line,
        )
        if len(numbers) > 1:
            return True
    return False
