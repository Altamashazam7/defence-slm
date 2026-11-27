"""Extract every raw PDF and HTML source into the Stage 2 interim directory."""

from __future__ import annotations

import json
import sys
from importlib import import_module
from pathlib import Path
from typing import Literal

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

extract_html = import_module("slm_defence.extract.html_extract").extract_html
extract_pdf = import_module("slm_defence.extract.pdf_extract").extract_pdf

RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
SUMMARY_FILE = "extraction_summary.json"

Status = Literal["processed", "skipped", "failed"]


def extract_all_sources(
    raw_dir: str | Path = RAW_DIR,
    interim_dir: str | Path = INTERIM_DIR,
) -> dict[str, object]:
    """Extract supported source documents, skipping existing text and JSON pairs."""
    source_dir = Path(raw_dir)
    output_dir = Path(interim_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    counts = {"processed": 0, "skipped": 0, "failed": 0}
    results: list[dict[str, object]] = []

    if not source_dir.is_dir():
        raise FileNotFoundError(f"Raw source directory does not exist: {source_dir}")

    for source_path in sorted(
        (path for path in source_dir.iterdir() if path.is_file()),
        key=lambda path: path.name.lower(),
    ):
        doc_id = source_path.name
        text_path = output_dir / f"{doc_id}.txt"
        report_path = output_dir / f"{doc_id}.json"

        if text_path.is_file() and report_path.is_file():
            status: Status = "skipped"
            counts[status] += 1
            results.append(
                {"file": source_path.name, "doc_id": doc_id, "status": status}
            )
            continue

        suffix = source_path.suffix.lower()
        if suffix not in {".pdf", ".html", ".htm"}:
            status = "failed"
            counts[status] += 1
            results.append(
                {
                    "file": source_path.name,
                    "doc_id": doc_id,
                    "status": status,
                    "error": f"Unsupported source type: {source_path.suffix or '<none>'}",
                }
            )
            continue

        try:
            if suffix == ".pdf":
                report = extract_pdf(source_path, doc_id, output_dir)
            else:
                report = extract_html(source_path, doc_id, output_dir)
        except Exception as error:  # noqa: BLE001
            status = "failed"
            counts[status] += 1
            results.append(
                {
                    "file": source_path.name,
                    "doc_id": doc_id,
                    "status": status,
                    "error": f"{type(error).__name__}: {error}",
                }
            )
            continue

        status = "processed"
        counts[status] += 1
        results.append(
            {
                "file": source_path.name,
                "doc_id": doc_id,
                "status": status,
                "extractor_used": report.extractor_used,
            }
        )

    summary: dict[str, object] = {
        "processed": counts["processed"],
        "skipped": counts["skipped"],
        "failed": counts["failed"],
        "results": results,
    }
    summary_path = output_dir / SUMMARY_FILE
    summary_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summary


def main() -> None:
    """Run extraction against the repository's raw and interim directories."""
    summary = extract_all_sources()
    print(f"processed {summary['processed']}")
    print(f"skipped {summary['skipped']}")
    print(f"failed {summary['failed']}")


if __name__ == "__main__":
    main()
