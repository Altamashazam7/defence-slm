"""Tests for PDF extraction using synthetic page text and mocked backends."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace, TracebackType
from typing import Self

import pytest

from slm_defence.extract.pdf_extract import extract_pdf
from slm_defence.extract.quality_report import clean_pages


class FakePdfPage:
    """A fake PDF page that supplies text and an optional table flag."""

    def __init__(self, text: str, has_tables: bool = False) -> None:
        """Create a fake page with synthetic text."""
        self.text = text
        self.has_tables = has_tables

    def get_text(self, _format: str) -> str:
        """Return synthetic page text."""
        return self.text

    def find_tables(self) -> SimpleNamespace:
        """Return a table-finder-shaped result without parsing table contents."""
        tables = [object()] if self.has_tables else []
        return SimpleNamespace(tables=tables)


class FakeDocument:
    """A context-managed collection of fake PDF pages."""

    def __init__(self, pages: list[FakePdfPage]) -> None:
        """Create a fake document from synthetic pages."""
        self.pages = pages

    def __enter__(self) -> Self:
        """Return this fake document from its context manager."""
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_value: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        """Close the fake document context."""

    def __iter__(self) -> Iterator[FakePdfPage]:
        """Iterate over the fake pages."""
        return iter(self.pages)


def test_pdf_extraction_cleans_pages_and_writes_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Repeated page furniture, page numbers, and split words are cleaned."""
    pages = [
        FakePdfPage(
            "Report title\n\n1\n\nInter-\nnational policy.\n\nA second paragraph.\n\nFooter"
        ),
        FakePdfPage(
            "Report title\n\n2\n\nAnother policy paragraph.\n\nFooter",
            has_tables=True,
        ),
    ]
    monkeypatch.setitem(
        sys.modules,
        "pymupdf",
        SimpleNamespace(open=lambda _path: FakeDocument(pages)),
    )

    report = extract_pdf("synthetic.pdf", "sample-doc", tmp_path)

    text_path = tmp_path / "sample-doc.txt"
    report_path = tmp_path / "sample-doc.json"
    extracted_text = text_path.read_text(encoding="utf-8")
    report_json = json.loads(report_path.read_text(encoding="utf-8"))

    assert "Report title" not in extracted_text
    assert "Footer" not in extracted_text
    assert "1\n" not in extracted_text
    assert "International policy." in extracted_text
    assert "A second paragraph." in extracted_text
    assert "\n\n" in extracted_text
    assert report.extractor_used == "pymupdf"
    assert report.tables_detected
    assert report_json["doc_id"] == "sample-doc"
    assert report_json["num_pages"] == 2
    assert report_json["tables_detected"] is True


def test_pdfplumber_is_used_when_pymupdf_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The fallback extracts text when the primary backend raises an error."""

    class FakePlumberPage:
        """A pdfplumber-shaped fake page."""

        def extract_text(self) -> str:
            """Return synthetic fallback text."""
            return "Fallback extracted paragraph."

        def find_tables(self) -> list[object]:
            """Report that this synthetic page has no tables."""
            return []

    class FakePlumberDocument:
        """A context-managed fake pdfplumber document."""

        def __init__(self) -> None:
            """Initialize the synthetic page collection."""
            self.pages = [FakePlumberPage()]

        def __enter__(self) -> Self:
            """Return this fake document from its context manager."""
            return self

        def __exit__(
            self,
            _exc_type: type[BaseException] | None,
            _exc_value: BaseException | None,
            _traceback: TracebackType | None,
        ) -> None:
            """Close the fake document context."""

    def fail_primary(_path: str) -> None:
        """Simulate a primary extractor failure."""
        raise ValueError("synthetic primary failure")

    monkeypatch.setitem(sys.modules, "pymupdf", SimpleNamespace(open=fail_primary))
    monkeypatch.setitem(
        sys.modules,
        "pdfplumber",
        SimpleNamespace(open=lambda _path: FakePlumberDocument()),
    )

    report = extract_pdf("synthetic.pdf", "fallback-doc", tmp_path)

    assert report.extractor_used == "pdfplumber"
    assert (tmp_path / "fallback-doc.txt").read_text(encoding="utf-8") == (
        "Fallback extracted paragraph."
    )


def test_clean_pages_flags_suspected_garbled_page() -> None:
    """Replacement characters identify a page for manual quality review."""
    result = clean_pages(["Readable page.", "Garbled \ufffd page."])

    assert result.suspected_garbled_pages == (2,)
