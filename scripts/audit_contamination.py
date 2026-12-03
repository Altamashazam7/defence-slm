"""Run the repository contamination checks on the actual train/test CSV inputs."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_PROJECT_ROOT / "src"))

from slm_defence.eval.contamination import (
    ContaminationRecord,
    evaluate_contamination,
)

_DEFAULT_TASK1 = _PROJECT_ROOT / "data" / "interim" / "task1_contexts.csv"
_DEFAULT_TASK2 = _PROJECT_ROOT / "data" / "interim" / "task2_reference_summaries.csv"
_DEFAULT_TEST = _PROJECT_ROOT / "data" / "test" / "own_test_set_100.csv"
_SOURCE_NOTE = re.compile(r"\bsource\s*:\s*([^;,\s]+)", re.IGNORECASE)


def _default_output_dir() -> Path:
    date = datetime.now().strftime("%Y_%m_%d")
    return _PROJECT_ROOT / "runs" / f"evaluation_{date}"


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        if not reader.fieldnames:
            raise ValueError(f"CSV file has no header: {path}")
        return list(reader)


def _required_value(row: dict[str, str], field: str, *, row_number: int) -> str:
    value = row.get(field, "").strip()
    if not value:
        raise ValueError(f"row {row_number} has an empty required field: {field}")
    return value


def _load_train_records(
    task1_path: Path,
    task2_path: Path,
) -> tuple[list[ContaminationRecord], dict[str, int], set[str]]:
    records: list[ContaminationRecord] = []
    source_doc_ids: set[str] = set()
    counts = {
        "task1_rows_read": 0,
        "task1_rows_used": 0,
        "task2_rows_read": 0,
        "task2_rows_used": 0,
    }

    for row_number, row in enumerate(_read_csv(task1_path), start=2):
        counts["task1_rows_read"] += 1
        context = (row.get("context") or "").strip()
        term = (row.get("term") or "").strip()
        expansion = (row.get("expansion") or "").strip()
        if not (context and term and expansion):
            continue
        doc_id = _required_value(row, "doc_id", row_number=row_number)
        records.append(ContaminationRecord(f"task1:{doc_id}:row-{row_number}", context))
        source_doc_ids.add(doc_id)
        counts["task1_rows_used"] += 1

    for row_number, row in enumerate(_read_csv(task2_path), start=2):
        counts["task2_rows_read"] += 1
        source_text = (row.get("source_text") or row.get("text") or "").strip()
        summary = (row.get("reference_summary") or row.get("summary") or "").strip()
        if not (source_text and summary):
            continue
        doc_id = _required_value(row, "doc_id", row_number=row_number)
        records.append(ContaminationRecord(f"task2:{doc_id}", source_text))
        source_doc_ids.add(doc_id)
        counts["task2_rows_used"] += 1

    if not records:
        raise ValueError(
            "no complete training input records found; refusing empty audit"
        )
    return records, counts, source_doc_ids


def _load_test_records(
    path: Path,
) -> tuple[list[ContaminationRecord], dict[str, int], set[str]]:
    rows = _read_csv(path)
    required = {"id", "task", "input", "notes"}
    records: list[ContaminationRecord] = []
    source_doc_ids: set[str] = set()
    for row_number, row in enumerate(rows, start=2):
        missing = [field for field in required if field not in row]
        if missing:
            raise ValueError(f"test CSV is missing required columns: {sorted(missing)}")
        row_id = _required_value(row, "id", row_number=row_number)
        text = _required_value(row, "input", row_number=row_number)
        match = _SOURCE_NOTE.search(row.get("notes") or "")
        if match is None:
            raise ValueError(
                f"test CSV row {row_number} ({row_id}) has no 'Source:' document "
                "identifier in notes; refusing to claim a document-ID comparison"
            )
        source_id = match.group(1).strip().strip("`'\"").rstrip(".")
        if not source_id:
            raise ValueError(f"test CSV row {row_number} has an empty source ID")
        task = _required_value(row, "task", row_number=row_number)
        if task not in {"acronym_expansion", "summarisation"}:
            raise ValueError(f"unsupported test task on row {row_number}: {task!r}")
        records.append(ContaminationRecord(f"test:{row_id}:{source_id}", text))
        source_doc_ids.add(source_id)

    if not records:
        raise ValueError("test CSV has no records; refusing empty audit")
    return records, {"test_rows_used": len(records)}, source_doc_ids


def _write_audit(
    *,
    train_records: list[ContaminationRecord],
    test_records: list[ContaminationRecord],
    counts: dict[str, int],
    shared_source_doc_ids: set[str],
    task1_path: Path,
    task2_path: Path,
    test_path: Path,
    output_path: Path,
    threshold: float,
) -> None:
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite existing audit: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    evaluate_contamination(
        train_records,
        test_records,
        output_path=output_path,
        minhash_threshold=threshold,
    )
    original_report = output_path.read_text(encoding="utf-8")
    header = [
        "# Contamination audit run",
        "",
        (
            "This report was generated from non-empty CSV inputs by "
            "`scripts/audit_contamination.py`."
        ),
        "",
        "## Inputs and included rows",
        "",
        f"- Task 1 input CSV: `{task1_path}`",
        f"- Task 1 training CSV rows read: {counts['task1_rows_read']}",
        f"- Task 1 complete training rows included: {counts['task1_rows_used']}",
        f"- Task 2 input CSV: `{task2_path}`",
        f"- Task 2 training CSV rows read: {counts['task2_rows_read']}",
        f"- Task 2 complete supervised training rows included: {counts['task2_rows_used']}",
        f"- Test input CSV: `{test_path}`",
        f"- Test input rows included: {counts['test_rows_used']}",
        f"- Training records compared: {len(train_records)}",
        f"- Test records compared: {len(test_records)}",
        "",
        "## Shared source-document IDs",
        "",
        *(
            [f"- `{doc_id}`" for doc_id in sorted(shared_source_doc_ids)]
            if shared_source_doc_ids
            else ["- None detected among the recorded source IDs."]
        ),
        "",
        (
            "Training inputs are the contexts/source passages used by the "
            "supervised loader; expected completions are not compared as model "
            "inputs."
        ),
        (
            "Test document identifiers are read from the test CSV `Source:` "
            "notes. The source-ID comparison is exact-string matching; verify "
            "that training and test source identifiers use the same naming "
            "convention."
        ),
        (
            "The underlying helper's document-ID section compares unique record "
            "IDs; the shared-source-ID section above is the source-document "
            "comparison."
        ),
        "",
        (
            "This textual check cannot determine whether the base model saw "
            "related material during pretraining and does not prove complete "
            "independence."
        ),
        "",
        "---",
        "",
    ]
    output_path.write_text(
        "\n".join(header) + original_report,
        encoding="utf-8",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit text overlap using the repository's contamination checks."
    )
    parser.add_argument("--train-task1", type=Path, default=_DEFAULT_TASK1)
    parser.add_argument("--train-task2", type=Path, default=_DEFAULT_TASK2)
    parser.add_argument("--test", type=Path, default=_DEFAULT_TEST)
    parser.add_argument("--output-dir", type=Path, default=_default_output_dir())
    parser.add_argument("--minhash-threshold", type=float, default=0.8)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not 0.0 <= args.minhash_threshold <= 1.0:
        raise ValueError("--minhash-threshold must be between 0 and 1")
    train_records, counts, train_source_ids = _load_train_records(
        args.train_task1, args.train_task2
    )
    test_records, test_counts, test_source_ids = _load_test_records(args.test)
    counts.update(test_counts)
    output_path = args.output_dir / "contamination.md"
    _write_audit(
        train_records=train_records,
        test_records=test_records,
        counts=counts,
        shared_source_doc_ids=train_source_ids & test_source_ids,
        task1_path=args.train_task1,
        task2_path=args.train_task2,
        test_path=args.test,
        output_path=output_path,
        threshold=args.minhash_threshold,
    )
    print(f"Contamination report: {output_path}")
    print(f"Training records compared: {len(train_records)}")
    print(f"Test records compared: {len(test_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
