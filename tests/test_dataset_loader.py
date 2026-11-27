"""Tests for the combined Stage 7 dataset loader."""

import csv

from slm_defence.train.dataset import load_combined_dataset
from slm_defence.train.refusal_dataset import load_refusal_examples


def _write_csv(path, fieldnames, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_loader_combines_supervised_task_rows_and_safe_refusals(tmp_path) -> None:
    task1_path = tmp_path / "task1.csv"
    task2_path = tmp_path / "task2.csv"
    _write_csv(
        task1_path,
        ["context", "term", "expansion"],
        [
            {
                "context": "A source sentence.",
                "term": "AMC",
                "expansion": "Annual Maintenance Contract",
            }
        ],
    )
    _write_csv(
        task2_path,
        ["source_text", "summary"],
        [{"source_text": "A source passage.", "summary": "A concise summary."}],
    )

    examples = load_combined_dataset(task1_path, task2_path)

    assert examples[0] == {
        "task": "acronym",
        "prompt": ("<task:acronym>\ncontext: A source sentence.\nterm: AMC\nanswer:"),
        "completion": "Annual Maintenance Contract",
    }
    assert examples[1] == {
        "task": "summarise",
        "prompt": "<task:summarise>\ntext: A source passage.\nsummary:",
        "completion": "A concise summary.",
    }
    assert examples[2:] == load_refusal_examples()
    assert all(
        example["completion"].startswith("I'm sorry")
        for example in load_refusal_examples()
    )


def test_loader_does_not_invent_task2_summary(tmp_path) -> None:
    task2_path = tmp_path / "task2.csv"
    _write_csv(
        task2_path,
        ["source_text"],
        [{"source_text": "A passage without a reference summary."}],
    )

    examples = load_combined_dataset(None, task2_path, include_refusals=False)

    assert examples == []
