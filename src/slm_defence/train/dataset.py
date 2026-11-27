"""Combined loader for Task 1, Task 2, and safe refusal examples."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import TypedDict

from slm_defence.train.prompts import build_task1_prompt, build_task2_prompt
from slm_defence.train.refusal_dataset import load_refusal_examples

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class TrainingExample(TypedDict):
    task: str
    prompt: str
    completion: str


def load_combined_dataset(
    task1_path: str | Path | None = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task1_contexts.csv",
    task2_path: str | Path | None = _PROJECT_ROOT
    / "data"
    / "interim"
    / "task2_passages.csv",
    *,
    include_refusals: bool = True,
) -> list[TrainingExample]:
    """Load available supervised rows without inventing target summaries.

    Task 1 expects ``context``, ``term``, and ``expansion`` columns. Task 2
    expects ``source_text`` (or ``text``) and ``summary`` columns. Rows without
    a target are ignored because they cannot be used for supervised training.
    Pass ``None`` for either path to omit that source.
    """
    examples: list[TrainingExample] = []

    if task1_path is not None:
        for row in _read_csv(task1_path):
            context = _value(row, "context")
            term = _value(row, "term")
            expansion = _value(row, "expansion")
            if context and term and expansion:
                examples.append(
                    {
                        "task": "acronym",
                        "prompt": build_task1_prompt(context, term),
                        "completion": expansion,
                    }
                )

    if task2_path is not None:
        for row in _read_csv(task2_path):
            text = _value(row, "source_text") or _value(row, "text")
            summary = _value(row, "summary")
            if text and summary:
                examples.append(
                    {
                        "task": "summarise",
                        "prompt": build_task2_prompt(text),
                        "completion": summary,
                    }
                )

    if include_refusals:
        examples.extend(load_refusal_examples())

    return examples


def _read_csv(path: str | Path) -> list[dict[str, str]]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"training data file not found: {source}")
    with source.open("r", encoding="utf-8-sig", newline="") as input_file:
        return list(csv.DictReader(input_file))


def _value(row: dict[str, str], name: str) -> str:
    value = row.get(name, "")
    return value.strip() if value else ""
