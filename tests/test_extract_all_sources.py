"""Tests for the Stage 2 source extraction runner."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scripts.extract_all_sources as extraction


def test_extract_all_sources_processes_supported_files_and_skips_existing(
    tmp_path: Path,
    monkeypatch,
) -> None:
    raw_dir = tmp_path / "raw"
    interim_dir = tmp_path / "interim"
    raw_dir.mkdir()
    interim_dir.mkdir()
    pdf_file = raw_dir / "report.pdf"
    html_file = raw_dir / "page.html"
    pdf_file.write_bytes(b"%PDF")
    html_file.write_text("<p>Text</p>", encoding="utf-8")

    existing_file = raw_dir / "existing.pdf"
    existing_file.write_bytes(b"%PDF")
    (interim_dir / "existing.pdf.txt").write_text("existing", encoding="utf-8")
    (interim_dir / "existing.pdf.json").write_text("{}", encoding="utf-8")

    calls: list[tuple[str, str]] = []

    def fake_html(source: Path, doc_id: str, output: Path):
        calls.append(("html", source.name))
        (output / f"{doc_id}.txt").write_text("HTML text", encoding="utf-8")
        (output / f"{doc_id}.json").write_text("{}", encoding="utf-8")
        return type("Report", (), {"extractor_used": "beautifulsoup4"})()

    def pdf_extractor(source: Path, doc_id: str, output: Path):
        calls.append(("pdf", source.name))
        (output / f"{doc_id}.txt").write_text("PDF text", encoding="utf-8")
        (output / f"{doc_id}.json").write_text("{}", encoding="utf-8")
        return type("Report", (), {"extractor_used": "pymupdf"})()

    monkeypatch.setattr(extraction, "extract_pdf", pdf_extractor)
    monkeypatch.setattr(extraction, "extract_html", fake_html)

    summary = extraction.extract_all_sources(raw_dir, interim_dir)

    assert summary["processed"] == 2
    assert summary["skipped"] == 1
    assert summary["failed"] == 0
    assert calls == [("html", "page.html"), ("pdf", "report.pdf")]
    assert (interim_dir / "extraction_summary.json").is_file()
    saved = json.loads((interim_dir / "extraction_summary.json").read_text())
    assert saved["processed"] == 2


def test_extract_all_sources_counts_failures(tmp_path: Path, monkeypatch) -> None:
    raw_dir = tmp_path / "raw"
    interim_dir = tmp_path / "interim"
    raw_dir.mkdir()
    (raw_dir / "bad.pdf").write_bytes(b"not a pdf")

    def failing_pdf(*_args):
        raise RuntimeError("broken PDF")

    monkeypatch.setattr(extraction, "extract_pdf", failing_pdf)

    summary = extraction.extract_all_sources(raw_dir, interim_dir)

    assert summary["processed"] == 0
    assert summary["skipped"] == 0
    assert summary["failed"] == 1
