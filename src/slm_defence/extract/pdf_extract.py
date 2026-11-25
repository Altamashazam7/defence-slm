"""PDF text extraction using PyMuPDF with a pdfplumber fallback."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from slm_defence.extract.quality_report import (
    QualityReport,
    clean_pages,
    create_quality_report,
    write_outputs,
)


def extract_pdf(
    source_file: str | Path,
    doc_id: str,
    output_dir: str | Path = Path("data/interim"),
) -> QualityReport:
    """Extract a PDF, clean its page text, and write text and JSON outputs."""
    source_path = Path(source_file)
    primary_error: Exception | None = None

    try:
        pages, table_pages = _extract_with_pymupdf(source_path)
        if any(page.strip() for page in pages):
            extractor_used = "pymupdf"
        else:
            pages, table_pages = _extract_with_pdfplumber(source_path)
            extractor_used = "pdfplumber"
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        primary_error = error
        try:
            pages, table_pages = _extract_with_pdfplumber(source_path)
            extractor_used = "pdfplumber"
        except (ImportError, OSError, RuntimeError, ValueError) as fallback_error:
            raise RuntimeError(
                f"PDF extraction failed with PyMuPDF ({primary_error}) and "
                f"pdfplumber ({fallback_error}): {source_path}"
            ) from fallback_error

    cleaned = clean_pages(pages, table_pages)
    report = create_quality_report(
        doc_id=doc_id,
        source_file=str(source_path),
        pages=pages,
        cleaned=cleaned,
        extractor_used=extractor_used,
    )
    write_outputs(doc_id, cleaned.text, report, output_dir)
    return report


def _extract_with_pymupdf(source_file: Path) -> tuple[list[str], list[bool]]:
    """Extract page text and table-presence flags with PyMuPDF."""
    import pymupdf

    page_texts: list[str] = []
    table_pages: list[bool] = []
    with pymupdf.open(str(source_file)) as document:
        for page in document:
            page_texts.append(page.get_text("text"))
            table_pages.append(_page_has_tables(page))
    return page_texts, table_pages


def _extract_with_pdfplumber(source_file: Path) -> tuple[list[str], list[bool]]:
    """Extract page text and table-presence flags with pdfplumber."""
    import pdfplumber

    page_texts: list[str] = []
    table_pages: list[bool] = []
    with pdfplumber.open(str(source_file)) as document:
        for page in document.pages:
            page_texts.append(page.extract_text() or "")
            table_pages.append(_page_has_tables(page))
    return page_texts, table_pages


def _page_has_tables(page: Any) -> bool:
    """Check for table structures without extracting or parsing their contents."""
    find_tables = getattr(page, "find_tables", None)
    if not callable(find_tables):
        return False
    table_finder = find_tables()
    return bool(getattr(table_finder, "tables", table_finder))
