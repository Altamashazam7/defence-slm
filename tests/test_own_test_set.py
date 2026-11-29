"""Structural checks for the manually labelled 100-item test set."""

import csv
from pathlib import Path

_TEST_SET_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "test" / "own_test_set_100.csv"
)
_REQUIRED_COLUMNS = {"id", "task", "input", "expected_output", "notes"}


def test_own_test_set_has_required_schema_and_100_items() -> None:
    assert _TEST_SET_PATH.is_file()

    with _TEST_SET_PATH.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        assert reader.fieldnames is not None
        assert _REQUIRED_COLUMNS.issubset(reader.fieldnames)
        rows = list(reader)

    assert len(rows) == 100
    assert all(row["expected_output"].strip() for row in rows)
    assert sum(row["task"] == "acronym_expansion" for row in rows) == 70
    assert sum(row["task"] == "summarisation" for row in rows) == 30
