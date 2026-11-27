"""Tests for DAP glossary parsing and real sentence context extraction."""

import csv
from pathlib import Path

from slm_defence.tasks.task1.contexts import find_contexts
from slm_defence.tasks.task1.glossary import (
    build_task1_dataset,
    parse_glossary,
)


def test_parse_glossary_pairs_and_ambiguous_terms() -> None:
    """Glossary rows and inline expansions retain source and ambiguity fields."""
    source_text = """
    Appendix T GLOSSARY
    AoN Acceptance of Necessity
    IDDM Indigenously Designed & Developed Manufactured
    ToT Transfer of Technology
    CHAPTER III
    The Request For Information (RFI) starts this procurement.
    The lowest bidder (L1) is evaluated.
    QR requirements vary by context. Approved GSQR details are attached.
    """

    entries = parse_glossary(
        source_text,
        doc_id="dap2020.pdf",
        source="DAP 2020 Appendix T",
        civilian_meanings={"QR": "quick response"},
    )
    by_term = {entry.term: entry for entry in entries}

    assert by_term["AoN"].expansion == "Acceptance of Necessity"
    assert by_term["IDDM"].expansion == "Indigenously Designed & Developed Manufactured"
    assert by_term["ToT"].expansion == "Transfer of Technology"
    assert by_term["RFI"].expansion == "Request For Information"
    assert by_term["L1"].expansion.casefold() == "lowest bidder"
    assert by_term["QR"].ambiguous
    assert by_term["QR"].civilian_meaning == "quick response"
    assert by_term["GSQR"].ambiguous
    assert by_term["GSQR"].expansion == ""
    assert by_term["AoN"].source == "DAP 2020 Appendix T"
    assert by_term["AoN"].doc_id == "dap2020.pdf"


def test_contexts_are_real_sentences_and_match_whole_terms() -> None:
    """Context records quote source sentences and avoid acronym substrings."""
    text = (
        "The Request For Information (RFI) starts this procurement. "
        "A BRFI reference is unrelated. "
        "The AoN was approved.\n\n"
        "A glossary fragment mentioning RFI"
    )
    entries = parse_glossary(
        "Appendix T GLOSSARY AoN Acceptance of Necessity "
        "CHAPTER III The Request For Information (RFI).",
        doc_id="dap2020.pdf",
    )

    contexts = find_contexts({"dap2020.pdf": text}, entries)
    rfi_contexts = [context for context in contexts if context.term == "RFI"]

    assert len(rfi_contexts) == 1
    assert rfi_contexts[0].context == (
        "The Request For Information (RFI) starts this procurement."
    )
    assert any(context.term == "AoN" for context in contexts)


def test_contexts_split_numbered_sentences() -> None:
    """Parenthesized document subparagraphs remain separate sentence contexts."""
    entries = parse_glossary(
        "Appendix T GLOSSARY RFI Request For Information "
        "AoN Acceptance of Necessity CHAPTER III.",
        doc_id="dap2020.pdf",
    )
    contexts = find_contexts(
        {"dap2020.pdf": "RFI starts the process. (i) AoN follows."},
        entries,
    )

    rfi_context = next(context for context in contexts if context.term == "RFI")
    aon_context = next(context for context in contexts if context.term == "AoN")
    assert rfi_context.context == "RFI starts the process."
    assert aon_context.context == "(i) AoN follows."


def test_build_task1_dataset_writes_glossary_and_context_csv(
    tmp_path: Path,
) -> None:
    """The dataset builder writes both requested glossary and context fields."""
    text_path = tmp_path / "dap.txt"
    glossary_path = tmp_path / "task1_glossary.csv"
    contexts_path = tmp_path / "task1_contexts.csv"
    text_path.write_text(
        "Appendix T GLOSSARY\nAoN Acceptance of Necessity\nCHAPTER III\n\n"
        "Acceptance of Necessity (AoN) is reviewed.",
        encoding="utf-8",
    )

    build_task1_dataset(
        dap_text_path=text_path,
        glossary_path=glossary_path,
        contexts_path=contexts_path,
    )

    with glossary_path.open(encoding="utf-8", newline="") as glossary_file:
        glossary_rows = list(csv.DictReader(glossary_file))
    with contexts_path.open(encoding="utf-8", newline="") as context_file:
        context_rows = list(csv.DictReader(context_file))

    assert glossary_rows[0]["term"] == "AoN"
    assert glossary_rows[0]["ambiguous"] == "True"
    assert context_rows[0]["term"] == "AoN"
    assert context_rows[0]["context"] == "Acceptance of Necessity (AoN) is reviewed."
