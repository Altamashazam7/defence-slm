"""Tests for held-out evaluation and contamination CLI input handling."""

import csv
import importlib.util
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str):
    script_path = _PROJECT_ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_evaluation = _load_script("evaluate_own_test_set")
_contamination = _load_script("audit_contamination")


def _write_csv(
    path: Path, fields: tuple[str, ...], rows: list[tuple[str, ...]]
) -> None:
    with path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(fields)
        writer.writerows(rows)


def test_evaluation_requires_explicit_task1_terms_and_writes_blank_template(
    tmp_path: Path,
) -> None:
    test_csv = tmp_path / "test.csv"
    _write_csv(
        test_csv,
        ("id", "task", "input", "expected_output", "notes"),
        [("A1", "acronym_expansion", "Context", "Expansion", "source")],
    )
    rows = _evaluation._read_test_rows(test_csv)

    with pytest.raises(ValueError, match="explicit, reviewed term"):
        _evaluation._load_task1_terms(rows, None)

    template = _evaluation._write_task1_term_template(rows, tmp_path / "run")
    with template.open(encoding="utf-8", newline="") as template_file:
        assert list(csv.DictReader(template_file)) == [{"id": "A1", "term": ""}]
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        _evaluation._write_task1_term_template(rows, tmp_path / "run")


def test_evaluation_scores_using_repository_metric_functions(tmp_path: Path) -> None:
    rows = [
        {
            "id": "A1",
            "task": "acronym_expansion",
            "input": "Context",
            "expected_output": "Defence Acquisition Council",
            "notes": "",
        },
        {
            "id": "S1",
            "task": "summarisation",
            "input": "Source passage",
            "expected_output": "Short factual summary.",
            "notes": "",
        },
    ]

    output_rows, metrics = _evaluation._score_predictions(
        rows,
        {"A1": "DAC"},
        {
            "A1": " defence acquisition council ",
            "S1": "Short factual summary.",
        },
    )

    assert metrics["task1"]["count"] == 1
    assert metrics["task1"]["correct"] == 1
    assert metrics["task2"]["count"] == 1
    assert metrics["task2"]["macro_rougeL_f1"] == 1.0
    assert output_rows[0]["exact_match"] is True
    assert output_rows[1]["rouge1"] == 1.0


def test_contamination_loader_uses_supervised_inputs_and_source_notes(
    tmp_path: Path,
) -> None:
    task1_csv = tmp_path / "task1.csv"
    task2_csv = tmp_path / "task2.csv"
    test_csv = tmp_path / "test.csv"
    _write_csv(
        task1_csv,
        ("term", "context", "expansion", "doc_id"),
        [
            ("DAC", "task one context", "Expansion", "dap2020.pdf"),
            ("", "incomplete context", "", "dap2020.pdf"),
        ],
    )
    _write_csv(
        task2_csv,
        ("passage_id", "doc_id", "source_text", "reference_summary"),
        [("p1", "pib_100.html", "task two passage", "summary")],
    )
    _write_csv(
        test_csv,
        ("id", "task", "input", "expected_output", "notes"),
        [
            (
                "A1",
                "acronym_expansion",
                "test context",
                "Expansion",
                "Source: pib_100.html. Checked in source.",
            )
        ],
    )

    train_records, counts, train_source_ids = _contamination._load_train_records(
        task1_csv, task2_csv
    )
    test_records, test_counts, test_source_ids = _contamination._load_test_records(
        test_csv
    )

    assert counts["task1_rows_read"] == 2
    assert counts["task1_rows_used"] == 1
    assert counts["task2_rows_used"] == 1
    assert len(train_records) == 2
    assert test_counts["test_rows_used"] == 1
    assert train_source_ids & test_source_ids == {"pib_100.html"}
    assert test_records[0].text == "test context"


def test_contamination_refuses_test_rows_without_source_notes(tmp_path: Path) -> None:
    test_csv = tmp_path / "test.csv"
    _write_csv(
        test_csv,
        ("id", "task", "input", "notes"),
        [("A1", "acronym_expansion", "context", "source not recorded")],
    )

    with pytest.raises(ValueError, match="no 'Source:' document identifier"):
        _contamination._load_test_records(test_csv)


def test_contamination_report_records_inputs_and_refuses_overwrite(
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "run" / "contamination.md"
    train_record = _contamination.ContaminationRecord("train:doc:1", "training text")
    test_record = _contamination.ContaminationRecord("test:A1:doc", "held-out text")
    counts = {
        "task1_rows_read": 1,
        "task1_rows_used": 1,
        "task2_rows_read": 1,
        "task2_rows_used": 1,
        "test_rows_used": 1,
    }

    _contamination._write_audit(
        train_records=[train_record],
        test_records=[test_record],
        counts=counts,
        shared_source_doc_ids={"doc"},
        task1_path=tmp_path / "task1.csv",
        task2_path=tmp_path / "task2.csv",
        test_path=tmp_path / "test.csv",
        output_path=report_path,
        threshold=0.8,
    )

    report = report_path.read_text(encoding="utf-8")
    assert f"`{tmp_path / 'task1.csv'}`" in report
    assert "Shared source-document IDs" in report
    assert "- `doc`" in report
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        _contamination._write_audit(
            train_records=[train_record],
            test_records=[test_record],
            counts=counts,
            shared_source_doc_ids={"doc"},
            task1_path=tmp_path / "task1.csv",
            task2_path=tmp_path / "task2.csv",
            test_path=tmp_path / "test.csv",
            output_path=report_path,
            threshold=0.8,
        )
