"""Run the labelled test set against the released adapter and save raw outputs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_PROJECT_ROOT / "src"))
sys.path.insert(0, str(_SCRIPTS_DIR))

from chat_with_adapter import (
    ADAPTER_PATH,
    BASE_MODEL,
    generate_response,
    load_model_and_tokenizer,
)

from slm_defence.eval.task1_metrics import Task1Example, evaluate_task1
from slm_defence.eval.task2_metrics import evaluate_task2
from slm_defence.tasks.task1.normalize import normalize_exact
from slm_defence.train.prompts import (
    build_task1_prompt,
    build_task2_prompt,
)

_DEFAULT_TEST_SET = _PROJECT_ROOT / "data" / "test" / "own_test_set_100.csv"
_REQUIRED_TEST_FIELDS = {"id", "task", "input", "expected_output"}
_PREDICTIONS_FILE = "predictions.csv"
_METRICS_FILE = "metrics.json"
_PREDICTION_FIELDS = (
    "id",
    "task",
    "term",
    "input",
    "expected_output",
    "predicted_output",
    "exact_match",
    "rouge1",
    "rouge2",
    "rougeL",
)


def _default_output_dir() -> Path:
    date = datetime.now().strftime("%Y_%m_%d")
    return _PROJECT_ROOT / "runs" / f"evaluation_{date}"


def _read_test_rows(path: str | Path) -> list[dict[str, str]]:
    """Load and validate labelled test rows without changing the source CSV."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"test CSV not found: {source}")
    with source.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        fields = set(reader.fieldnames or ())
        missing = _REQUIRED_TEST_FIELDS - fields
        if missing:
            raise ValueError(f"test CSV is missing required columns: {sorted(missing)}")
        rows = list(reader)

    if not rows:
        raise ValueError("test CSV has no data rows")
    seen_ids: set[str] = set()
    for row_number, row in enumerate(rows, start=2):
        row_id = (row.get("id") or "").strip()
        if not row_id:
            raise ValueError(f"test CSV row {row_number} has an empty id")
        if row_id in seen_ids:
            raise ValueError(f"test CSV contains duplicate id: {row_id}")
        seen_ids.add(row_id)
        task = (row.get("task") or "").strip()
        if task not in {"acronym_expansion", "summarisation"}:
            raise ValueError(f"unsupported task on row {row_number}: {task!r}")
        for field in ("input", "expected_output"):
            if not (row.get(field) or "").strip():
                raise ValueError(f"test CSV row {row_number} has an empty {field}")
        row["id"] = row_id
        row["task"] = task
    return rows


def _task1_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [row for row in rows if row["task"] == "acronym_expansion"]


def _load_task1_terms(
    rows: list[dict[str, str]],
    terms_path: str | Path | None,
) -> dict[str, str]:
    """Load explicit acronym terms from a sidecar or the test CSV itself."""
    acronym_rows = _task1_rows(rows)
    if not acronym_rows:
        return {}

    test_terms = {row["id"]: row.get("term", "").strip() for row in acronym_rows}
    if all(test_terms.values()) and terms_path is None:
        return test_terms
    if terms_path is None:
        raise ValueError(
            "acronym rows need an explicit, reviewed term for the trained prompt; "
            "create a sidecar with --write-task1-term-template, fill its term "
            "column, then pass --task1-terms <path>"
        )

    source = Path(terms_path)
    if not source.is_file():
        raise FileNotFoundError(f"task-1 term map not found: {source}")
    with source.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        if not {"id", "term"}.issubset(reader.fieldnames or ()):
            raise ValueError("task-1 term map must have columns: id, term")
        term_rows = list(reader)

    terms: dict[str, str] = {}
    for row_number, row in enumerate(term_rows, start=2):
        row_id = (row.get("id") or "").strip()
        term = (row.get("term") or "").strip()
        if not row_id or not term:
            raise ValueError(
                f"task-1 term map row {row_number} must have non-empty id and term"
            )
        if row_id in terms:
            raise ValueError(f"task-1 term map contains duplicate id: {row_id}")
        terms[row_id] = term

    expected_ids = {row["id"] for row in acronym_rows}
    if set(terms) != expected_ids:
        missing = sorted(expected_ids - set(terms))
        extra = sorted(set(terms) - expected_ids)
        raise ValueError(
            f"task-1 term map must cover exactly the acronym test IDs; "
            f"missing={missing}, extra={extra}"
        )
    return terms


def _write_task1_term_template(
    rows: list[dict[str, str]],
    output_dir: Path,
) -> Path:
    destination = output_dir / "task1_terms_template.csv"
    if destination.exists():
        raise FileExistsError(f"refusing to overwrite existing file: {destination}")
    output_dir.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(("id", "term"))
        for row in _task1_rows(rows):
            writer.writerow((row["id"], ""))
    return destination


def _prepare_output_paths(output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    predictions_path = output_dir / _PREDICTIONS_FILE
    metrics_path = output_dir / _METRICS_FILE
    existing = [path for path in (predictions_path, metrics_path) if path.exists()]
    if existing:
        raise FileExistsError(
            "refusing to overwrite existing evaluation output(s): "
            + ", ".join(str(path) for path in existing)
        )
    return predictions_path, metrics_path


def _score_predictions(
    rows: list[dict[str, str]],
    terms: dict[str, str],
    predictions: dict[str, str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Calculate the repository's exact-match and ROUGE scores."""
    task1_rows = _task1_rows(rows)
    summary_rows = [row for row in rows if row["task"] == "summarisation"]
    output_rows: list[dict[str, Any]] = []

    task1_metrics: dict[str, Any] | None = None
    if task1_rows:
        result = evaluate_task1(
            [
                Task1Example(
                    term=terms[row["id"]],
                    expected=row["expected_output"],
                    predicted=predictions[row["id"]],
                )
                for row in task1_rows
            ]
        )
        task1_metrics = {
            "count": result.total,
            "correct": result.correct,
            "normalized_exact_match": result.exact_match,
            "per_term": {
                term: {
                    "count": metric.total,
                    "correct": metric.correct,
                    "normalized_exact_match": metric.exact_match,
                }
                for term, metric in result.per_term.items()
            },
        }

    task2_metrics: dict[str, Any] | None = None
    task2_scores: dict[str, Any] = {}
    if summary_rows:
        result = evaluate_task2(
            [row["expected_output"] for row in summary_rows],
            [predictions[row["id"]] for row in summary_rows],
        )
        task2_metrics = {
            "count": result.count,
            "macro_rouge1_f1": result.rouge1,
            "macro_rouge2_f1": result.rouge2,
            "macro_rougeL_f1": result.rougeL,
        }
        task2_scores = {
            row["id"]: score
            for row, score in zip(summary_rows, result.per_example, strict=True)
        }

    for row in rows:
        predicted = predictions[row["id"]]
        output: dict[str, Any] = {
            "id": row["id"],
            "task": row["task"],
            "term": terms.get(row["id"], ""),
            "input": row["input"],
            "expected_output": row["expected_output"],
            "predicted_output": predicted,
            "exact_match": "",
            "rouge1": "",
            "rouge2": "",
            "rougeL": "",
        }
        if row["task"] == "acronym_expansion":
            output["exact_match"] = normalize_exact(
                row["expected_output"]
            ) == normalize_exact(predicted)
        else:
            score = task2_scores[row["id"]]
            output.update(
                rouge1=score.rouge1,
                rouge2=score.rouge2,
                rougeL=score.rougeL,
            )
        output_rows.append(output)

    return output_rows, {"task1": task1_metrics, "task2": task2_metrics}


def _write_results(
    predictions_path: Path,
    metrics_path: Path,
    output_rows: list[dict[str, Any]],
    metrics: dict[str, Any],
    *,
    test_path: Path,
    adapter_path: Path,
    max_new_tokens: int,
) -> None:
    with predictions_path.open("x", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=_PREDICTION_FIELDS)
        writer.writeheader()
        writer.writerows(output_rows)

    payload = {
        "created_at_utc": datetime.now(UTC).isoformat(),
        "base_model": BASE_MODEL,
        "adapter_path": str(adapter_path),
        "test_csv": str(test_path),
        "test_csv_sha256": hashlib.sha256(test_path.read_bytes()).hexdigest(),
        "test_rows": len(output_rows),
        "generation": {
            "max_new_tokens": max_new_tokens,
            "do_sample": False,
            "per_example_sequential_inference": True,
        },
        "metrics": metrics,
        "metric_notes": [
            "Task 1 uses the repository's normalized exact-match implementation.",
            "Task 2 uses the repository's macro-averaged ROUGE-1/2/L F1 implementation.",
            "These automatic text-overlap metrics are not a factuality or safety score.",
        ],
    }
    with metrics_path.open("x", encoding="utf-8") as output_file:
        json.dump(payload, output_file, indent=2, ensure_ascii=False)
        output_file.write("\n")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate the labelled test CSV with the released adapter."
    )
    parser.add_argument("--test-csv", type=Path, default=_DEFAULT_TEST_SET)
    parser.add_argument("--task1-terms", type=Path)
    parser.add_argument("--adapter", type=Path, default=ADAPTER_PATH)
    parser.add_argument("--output-dir", type=Path, default=_default_output_dir())
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument(
        "--write-task1-term-template",
        action="store_true",
        help="write blank task-1 term IDs and exit without loading the model",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.max_new_tokens < 1:
        raise ValueError("--max-new-tokens must be at least 1")
    rows = _read_test_rows(args.test_csv)

    if args.write_task1_term_template:
        path = _write_task1_term_template(rows, args.output_dir)
        print(f"Wrote blank term map; review and fill every term: {path}")
        return 0

    terms = _load_task1_terms(rows, args.task1_terms)
    if not args.adapter.is_dir():
        raise FileNotFoundError(
            f"adapter directory not found: {args.adapter}. "
            "Restore the supplied adapter before evaluation."
        )
    predictions_path, metrics_path = _prepare_output_paths(args.output_dir)

    model, tokenizer = load_model_and_tokenizer(adapter_path=args.adapter)
    predictions: dict[str, str] = {}
    for row in rows:
        if row["task"] == "acronym_expansion":
            prompt = build_task1_prompt(row["input"], terms[row["id"]])
        else:
            prompt = build_task2_prompt(row["input"])
        predictions[row["id"]] = generate_response(
            model,
            tokenizer,
            prompt,
            max_new_tokens=args.max_new_tokens,
        )

    output_rows, metrics = _score_predictions(rows, terms, predictions)
    _write_results(
        predictions_path,
        metrics_path,
        output_rows,
        metrics,
        test_path=args.test_csv,
        adapter_path=args.adapter,
        max_new_tokens=args.max_new_tokens,
    )
    print(f"Predictions: {predictions_path}")
    print(f"Metrics: {metrics_path}")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
