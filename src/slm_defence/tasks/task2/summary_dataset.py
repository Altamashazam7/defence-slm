"""Prepare teacher-input JSONL and an empty reference-summary CSV template."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import TypedDict

from slm_defence.tasks.task2.teacher_prompts import build_teacher_prompt

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_PASSAGE_FIELDS = ("passage_id", "doc_id", "source_text")
_REFERENCE_FIELDS = (
    "passage_id",
    "doc_id",
    "source_text",
    "reference_summary",
)
_PLACEHOLDER_TEXT = re.compile(
    r"\b(?:TODO|TBD|PLACEHOLDER|LOREM\s+IPSUM)\b"
    r"|\b(?:insert|enter|write)\s+(?:a\s+)?summary\b"
    r"|\bsummary\s+(?:goes\s+here|here)\b"
    r"|\[(?:[^\]]*summary[^\]]*)\]"
    r"|<(?:summary|placeholder)>",
    re.IGNORECASE,
)


class TeacherInput(TypedDict):
    passage_id: str
    doc_id: str
    source_text: str
    prompt: str


def prepare_summary_datasets(
    passages_path: str | Path = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task2_passages.csv",
    teacher_input_path: str | Path = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task2_teacher_input.jsonl",
    reference_summaries_path: str | Path = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task2_reference_summaries.csv",
) -> int:
    """Export teacher prompts and create a reference-summary schema if absent."""
    records = _read_teacher_inputs(passages_path)
    _write_teacher_inputs(records, teacher_input_path)
    _ensure_reference_summary_schema(reference_summaries_path)
    return len(records)


def validate_reference_summary(reference_summary: str, source_text: str) -> None:
    """Raise ``ValueError`` if a reference summary is empty, long, or a placeholder."""
    if not isinstance(reference_summary, str) or not reference_summary.strip():
        raise ValueError("reference_summary must be non-empty")
    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("source_text must be non-empty")
    if len(reference_summary.split()) >= len(source_text.split()):
        raise ValueError("reference_summary must be shorter than source_text")
    if _PLACEHOLDER_TEXT.search(reference_summary):
        raise ValueError("reference_summary must not contain placeholder text")


def _read_teacher_inputs(path: str | Path) -> list[TeacherInput]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Task 2 passages file not found: {source}")

    records: list[TeacherInput] = []
    with source.open("r", encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        if reader.fieldnames is None or not set(_PASSAGE_FIELDS).issubset(
            reader.fieldnames
        ):
            expected = ", ".join(_PASSAGE_FIELDS)
            raise ValueError(f"Task 2 passages CSV must contain: {expected}")

        for line_number, row in enumerate(reader, start=2):
            passage_id = row.get("passage_id")
            doc_id = row.get("doc_id")
            source_text = row.get("source_text")
            if not passage_id or not passage_id.strip():
                raise ValueError(f"passage_id is empty on CSV line {line_number}")
            if not doc_id or not doc_id.strip():
                raise ValueError(f"doc_id is empty on CSV line {line_number}")
            if not source_text or not source_text.strip():
                raise ValueError(f"source_text is empty on CSV line {line_number}")

            records.append(
                {
                    "passage_id": passage_id,
                    "doc_id": doc_id,
                    "source_text": source_text,
                    "prompt": build_teacher_prompt(source_text),
                }
            )
    return records


def _write_teacher_inputs(
    records: list[TeacherInput],
    path: str | Path,
) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="\n") as output_file:
        for record in records:
            output_file.write(json.dumps(record, ensure_ascii=False) + "\n")


def _ensure_reference_summary_schema(path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        with destination.open("r", encoding="utf-8-sig", newline="") as input_file:
            existing_fields = next(csv.reader(input_file), [])
        if tuple(existing_fields) != _REFERENCE_FIELDS:
            raise ValueError(
                f"reference summaries CSV must use schema: "
                f"{', '.join(_REFERENCE_FIELDS)}"
            )
        return

    with destination.open("x", encoding="utf-8", newline="") as output_file:
        csv.writer(output_file).writerow(_REFERENCE_FIELDS)
