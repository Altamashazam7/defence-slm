"""Tests for HTML extraction using synthetic HTML input."""

import json
from pathlib import Path

import pytest

from slm_defence.extract.html_extract import extract_html


def test_html_extraction_preserves_paragraphs_and_flags_tables(
    tmp_path: Path,
) -> None:
    """HTML text excludes page furniture and tables while preserving paragraphs."""
    source_file = tmp_path / "sample.html"
    source_file.write_text(
        """
        <html><body>
          <header>Repeated site header</header>
          <main>
            <p>First paragraph.</p>
            <p>Second paragraph.</p>
            <table><tr><td>Unparsed table content</td></tr></table>
            <script>ignored script</script>
          </main>
          <footer>Repeated site footer</footer>
        </body></html>
        """,
        encoding="utf-8",
    )

    report = extract_html(source_file, "html-doc", tmp_path / "interim")

    text = (tmp_path / "interim" / "html-doc.txt").read_text(encoding="utf-8")
    report_data = json.loads(
        (tmp_path / "interim" / "html-doc.json").read_text(encoding="utf-8")
    )

    assert text == "First paragraph.\n\nSecond paragraph."
    assert report.tables_detected
    assert report_data["extractor_used"] == "beautifulsoup4"
    assert report_data["num_pages"] == 1


def test_doc_id_cannot_escape_output_directory(tmp_path: Path) -> None:
    """An unsafe identifier is rejected before output files are written."""
    source_file = tmp_path / "sample.html"
    source_file.write_text("<p>Text</p>", encoding="utf-8")

    with pytest.raises(ValueError, match="doc_id"):
        extract_html(source_file, "../outside", tmp_path / "interim")
