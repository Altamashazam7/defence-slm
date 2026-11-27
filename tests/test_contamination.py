"""Tests for train/test contamination overlap checks."""

import pytest

from slm_defence.eval.contamination import (
    ContaminationRecord,
    evaluate_contamination,
)


def test_contamination_detects_id_exact_ngram_and_minhash_overlap(tmp_path) -> None:
    """A shared passage is reported by all applicable overlap methods."""
    text = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen"
    changed = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen!"
    report_path = tmp_path / "contamination.md"

    report = evaluate_contamination(
        [ContaminationRecord("shared-id", text)],
        [ContaminationRecord("shared-id", changed)],
        report_path,
        minhash_threshold=0.8,
    )

    assert report.document_id_overlap == ("shared-id",)
    assert len(report.exact_overlap) == 0
    assert len(report.ngram_overlap) == 1
    assert report.ngram_overlap[0].shared_ngrams == 2
    assert len(report.minhash_overlap) == 1
    assert report_path.is_file()
    assert "13-gram overlaps" in report_path.read_text(encoding="utf-8")


def test_contamination_detects_whitespace_normalized_exact_overlap(tmp_path) -> None:
    """Repeated spaces do not obscure an exact content match."""
    report = evaluate_contamination(
        [ContaminationRecord("train-1", "exact repeated text")],
        [ContaminationRecord("test-1", " exact   repeated text ")],
        tmp_path / "report.md",
    )

    assert len(report.exact_overlap) == 1


def test_contamination_empty_inputs_write_report(tmp_path) -> None:
    """Empty collections produce a valid report with no overlaps."""
    report_path = tmp_path / "report.md"

    report = evaluate_contamination([], [], report_path)

    assert report.document_id_overlap == ()
    assert report.exact_overlap == ()
    assert "Document ID overlaps: 0" in report_path.read_text(encoding="utf-8")


def test_empty_texts_do_not_match_as_minhash_contamination(tmp_path) -> None:
    """Empty signatures are not treated as identical content."""
    report = evaluate_contamination(
        [ContaminationRecord("train", "")],
        [ContaminationRecord("test", "")],
        tmp_path / "report.md",
    )

    assert report.minhash_overlap == ()


def test_contamination_validates_configuration_and_ids(tmp_path) -> None:
    """Invalid thresholds, permutation counts, and document IDs are rejected."""
    with pytest.raises(ValueError, match="between 0 and 1"):
        evaluate_contamination([], [], tmp_path / "report.md", minhash_threshold=1.1)
    with pytest.raises(ValueError, match="at least 1"):
        evaluate_contamination([], [], tmp_path / "report.md", num_perm=0)
    with pytest.raises(ValueError, match="doc_id"):
        evaluate_contamination(
            [ContaminationRecord("", "text")],
            [],
            tmp_path / "report.md",
        )
