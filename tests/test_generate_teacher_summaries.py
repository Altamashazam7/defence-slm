"""Tests for resumable, append-only teacher summary generation."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

_SCRIPT_PATH = (
    Path(__file__).resolve().parents[1] / "scripts" / "generate_teacher_summaries.py"
)
_SPEC = importlib.util.spec_from_file_location(
    "generate_teacher_summaries",
    _SCRIPT_PATH,
)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
generate_teacher_summaries = _MODULE.generate_teacher_summaries
validate_summary = _MODULE.validate_summary


def _write_teacher_input(path, records) -> None:
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )


def _record(passage_id: str) -> dict[str, str]:
    return {
        "passage_id": passage_id,
        "doc_id": "doc-1",
        "source_text": "source " * 300,
        "prompt": f"Prompt for {passage_id}",
    }


def test_generates_csv_and_resumes_without_overwriting_existing_rows(tmp_path) -> None:
    input_path = tmp_path / "teacher_input.jsonl"
    output_path = tmp_path / "reference_summaries.csv"
    _write_teacher_input(input_path, [_record("p1"), _record("p2")])
    output_path.write_text(
        "passage_id,doc_id,source_text,reference_summary\n"
        "p1,curated-doc,Curated source has more words,Existing reference.\n",
        encoding="utf-8",
    )
    generated_prompts = []
    summary = " ".join(["concise"] * 120)

    generated_count = generate_teacher_summaries(
        "test-model",
        input_path,
        output_path,
        text_generator=lambda prompt: generated_prompts.append(prompt) or summary,
    )

    with output_path.open(encoding="utf-8", newline="") as input_file:
        rows = list(csv.DictReader(input_file))
    assert generated_count == 1
    assert generated_prompts == ["Prompt for p2"]
    assert rows[0]["reference_summary"] == "Existing reference."
    assert rows[1]["passage_id"] == "p2"
    assert rows[1]["reference_summary"] == summary


def test_creates_header_and_warns_for_non_preferred_summary_length(tmp_path) -> None:
    input_path = tmp_path / "teacher_input.jsonl"
    output_path = tmp_path / "reference_summaries.csv"
    _write_teacher_input(input_path, [_record("p1")])

    with pytest.warns(UserWarning, match="preferred 100-200 word range"):
        count = generate_teacher_summaries(
            "test-model",
            input_path,
            output_path,
            text_generator=lambda _prompt: " ".join(["short"] * 20),
        )

    with output_path.open(encoding="utf-8", newline="") as input_file:
        rows = list(csv.reader(input_file))
    assert count == 1
    assert rows[0] == ["passage_id", "doc_id", "source_text", "reference_summary"]
    assert rows[1][0] == "p1"


def test_empty_input_still_creates_output_schema_without_loading_model(
    tmp_path,
) -> None:
    input_path = tmp_path / "teacher_input.jsonl"
    output_path = tmp_path / "reference_summaries.csv"
    input_path.write_text("", encoding="utf-8")

    assert generate_teacher_summaries("unused-model", input_path, output_path) == 0

    with output_path.open(encoding="utf-8", newline="") as output_file:
        rows = list(csv.reader(output_file))
    assert rows == [["passage_id", "doc_id", "source_text", "reference_summary"]]


@pytest.mark.parametrize(
    ("summary", "source_text", "error"),
    [
        (" ", "longer source text", "non-empty"),
        ("one two three four", "one two three four", "shorter"),
        ("summary", "", "source_text"),
    ],
)
def test_validate_summary_rejects_invalid_values(summary, source_text, error) -> None:
    with pytest.raises(ValueError, match=error):
        validate_summary(summary, source_text)


def test_validate_summary_marks_preferred_word_count() -> None:
    assert validate_summary("word " * 100, "source " * 250)
    assert not validate_summary("word " * 99, "source " * 250)


def test_existing_output_schema_is_not_replaced(tmp_path) -> None:
    input_path = tmp_path / "teacher_input.jsonl"
    output_path = tmp_path / "reference_summaries.csv"
    _write_teacher_input(input_path, [_record("p1")])
    original = "unexpected,columns\nexisting,row\n"
    output_path.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="must use columns"):
        generate_teacher_summaries(
            "test-model",
            input_path,
            output_path,
            text_generator=lambda _prompt: "unused",
        )

    assert output_path.read_text(encoding="utf-8") == original
