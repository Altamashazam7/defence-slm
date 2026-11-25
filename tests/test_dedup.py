"""Tests for exact and MinHash near-duplicate detection."""

import json
from pathlib import Path

from slm_defence.dedup import detect_duplicates


def test_exact_duplicates_are_reported_with_canonical_id(tmp_path: Path) -> None:
    """Byte-identical documents are grouped under the first sorted ID."""
    report_path = tmp_path / "duplicates.json"

    report = detect_duplicates(
        {
            "doc-b": "Identical document text.",
            "doc-a": "Identical document text.",
        },
        report_path=report_path,
    )

    assert len(report.exact_duplicates) == 1
    assert report.exact_duplicates[0].doc_id == "doc-b"
    assert report.exact_duplicates[0].duplicate_of == "doc-a"
    saved_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved_report["exact_duplicates"][0]["checksum"]


def test_near_duplicates_are_detected_and_saved(tmp_path: Path) -> None:
    """Highly overlapping synthetic text is reported as a near duplicate."""
    common_text = " ".join(f"sharedword{index}" for index in range(120))
    report_path = tmp_path / "nested" / "duplicates.json"

    report = detect_duplicates(
        {
            "doc-a": common_text,
            "doc-b": f"{common_text} one additional ending phrase",
            "doc-c": "Completely unrelated content about a separate subject.",
        },
        report_path=report_path,
        threshold=0.8,
    )

    assert any(
        pair.doc_id == "doc-b" and pair.duplicate_of == "doc-a"
        for pair in report.near_duplicates
    )
    saved_report = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved_report["near_duplicates"]
