"""Tests for the first-pass hallucination checker."""

import csv

from slm_defence.eval.hallucination import (
    HallucinationInput,
    audit_hallucinations,
    check_hallucination,
)


def test_hallucination_checker_flags_unsupported_values() -> None:
    """Missing dates, numbers, and likely named entities are reported."""
    source = (
        "The Defence Research and Development Organisation (DRDO) "
        "reported 5 systems in New Delhi on 12 May 2024."
    )

    result = check_hallucination(
        source,
        "DRDO reported 8 systems in New Delhi on 12 May 2025, "
        "according to Atlas Dynamics.",
        "annual-report",
    )

    assert result.hallucinated
    assert {(finding.category, finding.value) for finding in result.findings} >= {
        ("number", "8"),
        ("date", "12 May 2025"),
        ("named_entity", "Atlas Dynamics"),
    }


def test_hallucination_checker_accepts_source_supported_claims() -> None:
    """Dates, numbers, and entities present in the source are not flagged."""
    source = "India reported 12,500 systems on 2024-05-12."

    result = check_hallucination(
        source,
        "India reported 12,500 systems on 2024-05-12.",
    )

    assert not result.hallucinated
    assert result.findings == ()


def test_hallucination_checker_checks_entity_at_summary_start() -> None:
    """A single capitalized entity at the beginning is still checked."""
    result = check_hallucination(
        "The report contains no country name.", "India reported results."
    )

    assert ("named_entity", "India") in {
        (finding.category, finding.value) for finding in result.findings
    }


def test_audit_writes_csv_with_one_row_per_summary(tmp_path) -> None:
    """The output CSV includes the result and serialized finding details."""
    output_path = tmp_path / "hallucination_audit.csv"
    results = audit_hallucinations(
        [
            HallucinationInput(
                "doc-1", "Source contains 4 units.", "Source contains 9 units."
            ),
            HallucinationInput("doc-2", "No claims.", "No claims."),
        ],
        output_path,
    )

    with output_path.open(encoding="utf-8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert len(results) == 2
    assert rows[0]["doc_id"] == "doc-1"
    assert rows[0]["hallucinated"] == "True"
    assert '"value": "9"' in rows[0]["findings"]
    assert rows[1]["hallucinated"] == "False"
