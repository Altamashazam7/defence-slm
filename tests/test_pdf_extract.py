"""Tests for PDF extraction using synthetic page text and mocked backends."""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace, TracebackType
from typing import Self

import pytest

from slm_defence.extract.pdf_extract import _page_has_tables, extract_pdf
from slm_defence.extract.quality_report import clean_pages


class FakePdfPage:
    """A fake PDF page that supplies synthetic text."""

    def __init__(self, text: str) -> None:
        """Create a fake page with synthetic text."""
        self.text = text

    def get_text(self, _format: str) -> str:
        """Return synthetic page text."""
        return self.text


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

    def __len__(self) -> int:
        """Return the number of synthetic pages."""
        return len(self.pages)

    def load_page(self, page_index: int) -> FakePdfPage:
        """Return one synthetic page by index."""
        return self.pages[page_index]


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
            "Report title\n\n2\n\nAnother policy paragraph.\n\n"
            "Budget    120    135\n\nFooter"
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
    assert report.pages_successful == 2
    assert report.pages_failed == 0
    assert report.tables_detected
    assert report_json["doc_id"] == "sample-doc"
    assert report_json["num_pages"] == 2
    assert report_json["tables_detected"] is True
    assert report_json["pages_successful"] == 2
    assert report_json["pages_failed"] == 0


@pytest.mark.parametrize(
    ("page_text", "expected"),
    [
        ("Department    Budget    Actual", True),
        ("2021 2022 2023", True),
        ("Department | Budget | Actual", True),
        ("A page with one value, 2024, in ordinary prose.", False),
        ("A page without tabular-looking text.", False),
    ],
)
def test_page_has_tables_uses_text_heuristics(
    page_text: str,
    expected: bool,
) -> None:
    """Repeated columns, numeric rows, and delimited cells are flagged quickly."""
    assert _page_has_tables(page_text) is expected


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
    assert report.pages_successful == 1
    assert report.pages_failed == 0
    assert (tmp_path / "fallback-doc.txt").read_text(encoding="utf-8") == (
        "Fallback extracted paragraph."
    )


def test_empty_pymupdf_text_does_not_trigger_pdfplumber(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Empty text is an extraction result, not a reason to run the slow fallback."""
    monkeypatch.setitem(
        sys.modules,
        "pymupdf",
        SimpleNamespace(open=lambda _path: FakeDocument([FakePdfPage("")])),
    )
    monkeypatch.setitem(
        sys.modules,
        "pdfplumber",
        SimpleNamespace(open=lambda _path: pytest.fail("unexpected pdfplumber call")),
    )

    report = extract_pdf("empty.pdf", "empty-doc", tmp_path)

    assert report.extractor_used == "pymupdf"
    assert report.pages_successful == 1
    assert report.pages_failed == 0


def test_failed_pymupdf_page_uses_page_fallback_and_continues(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A failed page is isolated while later pages are still extracted."""

    class FailingPdfPage(FakePdfPage):
        """A fake page whose PyMuPDF text extraction fails."""

        def get_text(self, _format: str) -> str:
            """Raise the simulated page extraction failure."""
            raise RuntimeError("synthetic page failure")

    class FakePlumberPage:
        """A pdfplumber-shaped fake page."""

        def extract_text(self) -> str:
            """Return text from the page-level fallback."""
            return "Recovered first page."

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

    pages = [FailingPdfPage(""), FakePdfPage("Second page extracted.")]
    monkeypatch.setitem(
        sys.modules,
        "pymupdf",
        SimpleNamespace(open=lambda _path: FakeDocument(pages)),
    )
    monkeypatch.setitem(
        sys.modules,
        "pdfplumber",
        SimpleNamespace(open=lambda _path: FakePlumberDocument()),
    )

    report = extract_pdf("partial.pdf", "partial-doc", tmp_path)
    extracted_text = (tmp_path / "partial-doc.txt").read_text(encoding="utf-8")

    assert report.pages_successful == 2
    assert report.pages_failed == 0
    assert "Recovered first page." in extracted_text
    assert "Second page extracted." in extracted_text
    assert "PyMuPDF failed to extract page 1" in caplog.text


def test_page_failure_is_counted_and_remaining_pages_are_kept(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A failed page with failed fallback is logged and counted as incomplete."""

    class FailingPdfPage(FakePdfPage):
        """A fake page whose PyMuPDF text extraction fails."""

        def get_text(self, _format: str) -> str:
            """Raise the simulated page extraction failure."""
            raise RuntimeError("synthetic page failure")

    class FailingPlumberPage:
        """A pdfplumber-shaped fake page that fails to extract text."""

        def extract_text(self) -> str:
            """Raise the simulated fallback failure."""
            raise RuntimeError("synthetic fallback failure")

    class FakePlumberDocument:
        """A context-managed fake pdfplumber document."""

        def __init__(self) -> None:
            """Initialize the synthetic page collection."""
            self.pages = [FailingPlumberPage()]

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

    monkeypatch.setitem(
        sys.modules,
        "pymupdf",
        SimpleNamespace(
            open=lambda _path: FakeDocument(
                [FailingPdfPage(""), FakePdfPage("Second page extracted.")]
            )
        ),
    )
    monkeypatch.setitem(
        sys.modules,
        "pdfplumber",
        SimpleNamespace(open=lambda _path: FakePlumberDocument()),
    )

    report = extract_pdf("partial.pdf", "failed-page-doc", tmp_path)
    extracted_text = (tmp_path / "failed-page-doc.txt").read_text(encoding="utf-8")

    assert report.pages_successful == 1
    assert report.pages_failed == 1
    assert "Second page extracted." in extracted_text
    assert "pdfplumber also failed on page 1" in caplog.text


def test_clean_pages_flags_suspected_garbled_page() -> None:
    """Replacement characters identify a page for manual quality review."""
    result = clean_pages(["Readable page.", "Garbled \ufffd page."])

    assert result.suspected_garbled_pages == (2,)
