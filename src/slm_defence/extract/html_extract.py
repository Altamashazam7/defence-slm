"""HTML text extraction with table detection and BeautifulSoup."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from bs4 import BeautifulSoup, Tag

from slm_defence.extract.quality_report import (
    QualityReport,
    clean_pages,
    create_quality_report,
    write_outputs,
)

_BLOCK_TAGS = (
    "address",
    "blockquote",
    "dd",
    "dt",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "li",
    "p",
    "pre",
)


def extract_html(
    source_file: str | Path,
    doc_id: str,
    output_dir: str | Path = Path("data/interim"),
) -> QualityReport:
    """Extract an HTML document and write its cleaned text and JSON report."""
    source_path = Path(source_file)
    html = source_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    tables_detected = soup.find("table") is not None

    for element in soup.find_all(
        ["script", "style", "noscript", "nav", "header", "footer"]
    ):
        element.decompose()
    for table in soup.find_all("table"):
        table.decompose()

    page_text = "\n\n".join(_extract_blocks(soup))
    pages = [page_text]
    cleaned = clean_pages(pages, [tables_detected])
    report = create_quality_report(
        doc_id=doc_id,
        source_file=str(source_path),
        pages=pages,
        cleaned=cleaned,
        extractor_used="beautifulsoup4",
    )
    write_outputs(doc_id, cleaned.text, report, output_dir)
    return report


def _extract_blocks(soup: BeautifulSoup) -> Iterable[str]:
    """Yield top-level semantic text blocks without duplicating nested content."""
    blocks = [
        element
        for element in soup.find_all(_BLOCK_TAGS)
        if not any(
            isinstance(parent, Tag) and parent.name in _BLOCK_TAGS
            for parent in element.parents
        )
    ]
    if blocks:
        return (
            text for element in blocks if (text := element.get_text(" ", strip=True))
        )
    fallback_text = soup.get_text(" ", strip=True)
    return (fallback_text,) if fallback_text else ()
