"""Tests for passage construction, validation, and stable identifiers."""

import csv
from pathlib import Path

from slm_defence.tasks.task2.passages import (
    Passage,
    build_passages,
    build_task2_dataset,
)
from slm_defence.tasks.task2.validation import validate_passages


def _words(count: int) -> str:
    """Return synthetic text with exactly ``count`` whitespace-delimited words."""
    return " ".join(f"word{index}" for index in range(count))


def test_minimum_length_is_enforced() -> None:
    """A 499-word passage is rejected and a 500-word passage is accepted."""
    candidates = build_passages({"short": _words(499), "minimum": _words(500)})

    result = validate_passages(candidates)

    assert [passage.doc_id for passage in result.accepted] == ["minimum"]
    assert result.rejected[0].reason == "under_minimum"


def test_empty_passage_is_rejected() -> None:
    """Whitespace-only source text is treated as empty."""
    result = validate_passages([Passage("empty", "document", " \n\t ")])

    assert not result.accepted
    assert result.rejected[0].reason == "empty"


def test_maximum_length_is_enforced_and_long_documents_are_split() -> None:
    """Validation rejects an oversized passage and construction keeps chunks in range."""
    oversized = Passage("too-long", "document", _words(1501))
    result = validate_passages([oversized])

    assert result.rejected[0].reason == "over_maximum"
    chunks = build_passages({"document": _words(1600)})
    assert len(chunks) == 2
    assert all(500 <= passage.word_count <= 1500 for passage in chunks)


def test_duplicate_text_is_removed() -> None:
    """Whitespace-equivalent copies keep the first stable passage only."""
    text = _words(500)
    passages = [
        Passage("first", "doc-a", text),
        Passage("second", "doc-b", f"  {text}  "),
    ]

    result = validate_passages(passages)

    assert [passage.passage_id for passage in result.accepted] == ["first"]
    assert result.rejected[0].reason == "duplicate_text"


def test_passage_ids_are_stable_across_runs() -> None:
    """Identical document inputs produce the same content-derived passage IDs."""
    documents = {"stable-doc": _words(1200)}

    first = build_passages(documents)
    second = build_passages(documents)

    assert [passage.passage_id for passage in first] == [
        passage.passage_id for passage in second
    ]


def test_dataset_builder_writes_required_columns(tmp_path: Path) -> None:
    """The input directory reader writes validated rows using the CSV schema."""
    input_dir = tmp_path / "interim"
    input_dir.mkdir()
    (input_dir / "sample.txt").write_text(_words(500), encoding="utf-8")
    output_path = input_dir / "task2_passages.csv"

    result = build_task2_dataset(input_dir, output_path)

    with output_path.open(encoding="utf-8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert len(result.accepted) == 1
    assert list(rows[0]) == ["passage_id", "doc_id", "word_count", "source_text"]
    assert rows[0]["doc_id"] == "sample"
