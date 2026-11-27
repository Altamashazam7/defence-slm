"""Construct stable, word-bounded passages from cleaned document text."""

from __future__ import annotations

import csv
import hashlib
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from slm_defence.tasks.task2.validation import ValidationResult

_WORD = re.compile(r"\S+")
_CSV_FIELDS = ("passage_id", "doc_id", "word_count", "source_text")


@dataclass(frozen=True)
class Passage:
    """A contiguous passage of source text with a stable identifier."""

    passage_id: str
    doc_id: str
    source_text: str

    @property
    def word_count(self) -> int:
        """Return the number of whitespace-delimited words in the passage."""
        return len(self.source_text.split())


def build_passages(
    documents: Mapping[str, str],
    minimum_words: int = 500,
    maximum_words: int = 1500,
) -> tuple[Passage, ...]:
    """Split documents into stable, balanced passages within the word limits.

    Passage text is sliced directly from each input document so its wording and
    punctuation are preserved. When the document length permits, chunk sizes are
    balanced to avoid a short final fragment.
    """
    _validate_word_limits(minimum_words, maximum_words)
    passages: list[Passage] = []

    for doc_id, source_text in sorted(documents.items()):
        if not doc_id:
            raise ValueError("doc_id must not be empty")
        word_matches = list(_WORD.finditer(source_text))
        total_words = len(word_matches)
        if not word_matches:
            passages.append(_make_passage(doc_id, ""))
            continue

        chunk_count = math.ceil(total_words / maximum_words)
        base_size, remainder = divmod(total_words, chunk_count)
        if base_size < minimum_words:
            chunk_sizes = [maximum_words] * (chunk_count - 1)
            chunk_sizes.append(total_words - sum(chunk_sizes))
        else:
            chunk_sizes = [
                base_size + (1 if index < remainder else 0)
                for index in range(chunk_count)
            ]

        start_word = 0
        for chunk_size in chunk_sizes:
            end_word = start_word + chunk_size
            start_offset = word_matches[start_word].start()
            end_offset = word_matches[end_word - 1].end()
            passage_text = source_text[start_offset:end_offset]
            passages.append(_make_passage(doc_id, passage_text))
            start_word = end_word

    return tuple(passages)


def build_task2_dataset(
    input_dir: str | Path = Path("data/interim"),
    output_path: str | Path = Path("data/interim/task2_passages.csv"),
    minimum_words: int = 500,
    maximum_words: int = 1500,
) -> ValidationResult:
    """Read cleaned ``.txt`` documents, validate passages, and write a CSV."""
    from slm_defence.tasks.task2.validation import validate_passages

    _validate_word_limits(minimum_words, maximum_words)
    source_directory = Path(input_dir)
    if not source_directory.is_dir():
        raise FileNotFoundError(
            f"cleaned document directory not found: {source_directory}"
        )
    source_files = sorted(
        path
        for path in source_directory.glob("*.txt")
        if path.is_file() and path.name != Path(output_path).name
    )
    if not source_files:
        raise FileNotFoundError(
            f"no cleaned .txt documents found in {source_directory}"
        )
    documents = {path.stem: path.read_text(encoding="utf-8") for path in source_files}
    candidates = build_passages(documents, minimum_words, maximum_words)
    result = validate_passages(candidates, minimum_words, maximum_words)
    _write_passages_csv(result.accepted, output_path)
    return result


def _validate_word_limits(minimum_words: int, maximum_words: int) -> None:
    """Ensure passage limits are positive and ordered."""
    if minimum_words < 1 or maximum_words < minimum_words:
        raise ValueError("word limits must satisfy 1 <= minimum_words <= maximum_words")


def _make_passage(doc_id: str, source_text: str) -> Passage:
    """Create a passage ID from its document ID and normalized source text."""
    normalized_text = " ".join(source_text.split())
    digest = hashlib.sha256(f"{doc_id}\0{normalized_text}".encode()).hexdigest()
    return Passage(
        passage_id=f"{doc_id}-{digest[:16]}",
        doc_id=doc_id,
        source_text=source_text,
    )


def _write_passages_csv(
    passages: tuple[Passage, ...],
    output_path: str | Path,
) -> Path:
    """Write accepted passages with the required column order."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=_CSV_FIELDS)
        writer.writeheader()
        writer.writerows(
            {
                "passage_id": passage.passage_id,
                "doc_id": passage.doc_id,
                "word_count": passage.word_count,
                "source_text": passage.source_text,
            }
            for passage in passages
        )
    return destination
