"""Tests for preparing Task 2 teacher inputs and summary templates."""

import csv
import json

import pytest

from slm_defence.tasks.task2.summary_dataset import (
    prepare_summary_datasets,
    validate_reference_summary,
)
from slm_defence.tasks.task2.teacher_prompts import build_teacher_prompt


def test_prepare_writes_jsonl_and_header_only_reference_csv(tmp_path) -> None:
    passages_path = tmp_path / "task2_passages.csv"
    teacher_input_path = tmp_path / "task2_teacher_input.jsonl"
    summaries_path = tmp_path / "task2_reference_summaries.csv"
    with passages_path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=["passage_id", "doc_id", "word_count", "source_text"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "passage_id": "passage-1",
                "doc_id": "document-1",
                "word_count": 501,
                "source_text": "Source passage with 12 units dated 2024-01-02.",
            }
        )

    count = prepare_summary_datasets(
        passages_path,
        teacher_input_path,
        summaries_path,
    )

    records = [
        json.loads(line)
        for line in teacher_input_path.read_text(encoding="utf-8").splitlines()
    ]
    assert count == 1
    assert records[0]["passage_id"] == "passage-1"
    assert records[0]["doc_id"] == "document-1"
    assert records[0]["source_text"] == (
        "Source passage with 12 units dated 2024-01-02."
    )
    assert "100-200 words" in records[0]["prompt"]
    assert "Do not add any facts" in records[0]["prompt"]
    assert "Preserve numbers and dates" in records[0]["prompt"]
    with summaries_path.open(encoding="utf-8", newline="") as input_file:
        rows = list(csv.reader(input_file))
    assert rows == [["passage_id", "doc_id", "source_text", "reference_summary"]]


def test_existing_reference_summary_rows_are_preserved(tmp_path) -> None:
    passages_path = tmp_path / "task2_passages.csv"
    summaries_path = tmp_path / "task2_reference_summaries.csv"
    passages_path.write_text(
        "passage_id,doc_id,source_text\np1,d1,Source text.\n",
        encoding="utf-8",
    )
    existing = (
        "passage_id,doc_id,source_text,reference_summary\n"
        "p1,d1,Source text.,Curated reference.\n"
    )
    summaries_path.write_text(existing, encoding="utf-8")

    prepare_summary_datasets(
        passages_path,
        tmp_path / "teacher.jsonl",
        summaries_path,
    )

    assert summaries_path.read_text(encoding="utf-8") == existing


def test_teacher_prompt_requests_required_summary_style() -> None:
    prompt = build_teacher_prompt("Source text.")

    assert "100-200 words" in prompt
    assert "Do not add any facts" in prompt
    assert "Preserve numbers and dates" in prompt
    assert "concise" in prompt
    assert "Source text." in prompt


@pytest.mark.parametrize(
    ("reference_summary", "source_text", "error"),
    [
        (" ", "A longer source passage.", "non-empty"),
        ("This summary is longer than source.", "Short source.", "shorter"),
        (
            "TODO(measured)",
            "A much longer source passage with enough words.",
            "placeholder",
        ),
    ],
)
def test_reference_summary_validator_rejects_invalid_values(
    reference_summary, source_text, error
) -> None:
    with pytest.raises(ValueError, match=error):
        validate_reference_summary(reference_summary, source_text)


def test_reference_summary_validator_accepts_short_non_placeholder_text() -> None:
    validate_reference_summary(
        "A short factual summary.",
        "This is a longer source passage with several relevant factual details.",
    )
