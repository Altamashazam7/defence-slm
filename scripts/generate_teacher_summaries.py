"""Generate Task 2 teacher summaries and append them to the reference CSV."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_INPUT_PATH = _PROJECT_ROOT / "data" / "interim" / "task2_teacher_input.jsonl"
_DEFAULT_OUTPUT_PATH = (
    _PROJECT_ROOT / "data" / "interim" / "task2_reference_summaries.csv"
)
_CSV_FIELDS = ("passage_id", "doc_id", "source_text", "reference_summary")
_MAX_NEW_TOKENS = 512


class TeacherInput(TypedDict):
    passage_id: str
    doc_id: str
    source_text: str
    prompt: str


TextGenerator = Callable[[str], str]


def validate_summary(summary: str, source_text: str) -> bool:
    """Reject invalid summaries and return whether the preferred length is met."""
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("summary must be non-empty")
    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("source_text must be non-empty")
    summary_words = len(summary.split())
    if summary_words >= len(source_text.split()):
        raise ValueError("summary must be shorter than source_text")
    return 100 <= summary_words <= 200


def generate_teacher_summaries(
    model_name: str,
    input_path: str | Path = _DEFAULT_INPUT_PATH,
    output_path: str | Path = _DEFAULT_OUTPUT_PATH,
    *,
    text_generator: TextGenerator | None = None,
) -> int:
    """Generate pending summaries, preserving all rows already in the output."""
    inputs = _read_teacher_inputs(input_path)
    destination = Path(output_path)
    existing_ids = _read_existing_ids(destination)
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8", newline="") as output_file:
            csv.writer(output_file).writerow(_CSV_FIELDS)
    pending = [record for record in inputs if record["passage_id"] not in existing_ids]
    if not pending:
        return 0

    generate_text = text_generator or _load_text_generator(model_name)

    generated_count = 0
    with destination.open("a", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=_CSV_FIELDS)
        for record in pending:
            summary = generate_text(record["prompt"]).strip()
            preferred_length = validate_summary(summary, record["source_text"])
            if not preferred_length:
                warnings.warn(
                    f"Summary for passage {record['passage_id']} is outside "
                    "the preferred 100-200 word range.",
                    stacklevel=2,
                )
            writer.writerow(
                {
                    "passage_id": record["passage_id"],
                    "doc_id": record["doc_id"],
                    "source_text": record["source_text"],
                    "reference_summary": summary,
                }
            )
            output_file.flush()
            generated_count += 1
    return generated_count


def _read_teacher_inputs(path: str | Path) -> list[TeacherInput]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Teacher input JSONL not found: {source}")

    records: list[TeacherInput] = []
    seen_ids: set[str] = set()
    with source.open("r", encoding="utf-8-sig") as input_file:
        for line_number, line in enumerate(input_file, start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on teacher input line {line_number}"
                ) from error
            if not isinstance(item, dict):
                raise TypeError(
                    f"Teacher input line {line_number} must contain a JSON object"
                )

            values = {
                field: item.get(field)
                for field in ("passage_id", "doc_id", "source_text", "prompt")
            }
            for field, value in values.items():
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"{field} is empty or invalid on teacher input "
                        f"line {line_number}"
                    )
            passage_id = values["passage_id"]
            if passage_id in seen_ids:
                raise ValueError(f"Duplicate passage_id in teacher input: {passage_id}")
            seen_ids.add(passage_id)
            records.append(
                {
                    "passage_id": passage_id,
                    "doc_id": values["doc_id"],
                    "source_text": values["source_text"],
                    "prompt": values["prompt"],
                }
            )
    return records


def _read_existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()

    with path.open("r", encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        if tuple(reader.fieldnames or ()) != _CSV_FIELDS:
            raise ValueError(
                "Reference summaries CSV must use columns: " + ", ".join(_CSV_FIELDS)
            )
        existing_ids: set[str] = set()
        for line_number, row in enumerate(reader, start=2):
            if None in row or any(
                not isinstance(row.get(field), str) or not row[field].strip()
                for field in _CSV_FIELDS
            ):
                raise ValueError(f"Incomplete output row on CSV line {line_number}")
            passage_id = row.get("passage_id")
            try:
                validate_summary(row["reference_summary"], row["source_text"])
            except ValueError as error:
                raise ValueError(
                    f"Invalid existing summary on output CSV line {line_number}: "
                    f"{error}"
                ) from error
            if passage_id in existing_ids:
                raise ValueError(f"Duplicate passage_id in output CSV: {passage_id}")
            existing_ids.add(passage_id)
        return existing_ids


def _load_text_generator(model_name: str) -> TextGenerator:
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as error:
        raise ImportError(
            "Teacher inference requires the project 'train' dependencies; "
            "install them with `uv sync --extra train`."
        ) from error

    tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=True)
    if tokenizer.pad_token is None and tokenizer.eos_token is not None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_name)
    model.eval()

    def generate_text(prompt: str) -> str:
        inputs = tokenizer(prompt, return_tensors="pt")
        inputs = inputs.to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs,
                max_new_tokens=_MAX_NEW_TOKENS,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
            )
        prompt_length = inputs["input_ids"].shape[1]
        return tokenizer.decode(
            output[0][prompt_length:],
            skip_special_tokens=True,
        )

    return generate_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model-name", required=True, help="Hugging Face model name or path"
    )
    parser.add_argument("--input", type=Path, default=_DEFAULT_INPUT_PATH)
    parser.add_argument("--output", type=Path, default=_DEFAULT_OUTPUT_PATH)
    args = parser.parse_args(argv)

    generated_count = generate_teacher_summaries(
        args.model_name,
        args.input,
        args.output,
    )
    print(f"Generated {generated_count} reference summaries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
