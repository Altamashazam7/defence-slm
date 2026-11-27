"""Train/test overlap checks using IDs, exact text, n-grams, and MinHash."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from datasketch import MinHash

_TOKEN = re.compile(r"\w+", re.UNICODE)
_MINHASH_SEED = 1


@dataclass(frozen=True)
class ContaminationRecord:
    """One document or passage in a train or test collection."""

    doc_id: str
    text: str


@dataclass(frozen=True)
class OverlapPair:
    """A pair of train/test records with measured textual overlap."""

    train_id: str
    test_id: str
    similarity: float
    shared_ngrams: int = 0


@dataclass(frozen=True)
class ContaminationReport:
    """Detected document-ID, exact-text, n-gram, and MinHash overlaps."""

    document_id_overlap: tuple[str, ...]
    exact_overlap: tuple[OverlapPair, ...]
    ngram_overlap: tuple[OverlapPair, ...]
    minhash_overlap: tuple[OverlapPair, ...]
    minhash_threshold: float

    def to_markdown(self) -> str:
        """Render the contamination findings as a concise Markdown report."""
        lines = [
            "# Contamination audit",
            "",
            (
                "This first-pass audit compares supplied train and test records. "
                "An empty result means no records were supplied or no overlap was found."
            ),
            "",
            f"- MinHash Jaccard threshold: {self.minhash_threshold:.3f}",
            f"- Document ID overlaps: {len(self.document_id_overlap)}",
            f"- Exact text overlaps: {len(self.exact_overlap)}",
            f"- Shared 13-gram pairs: {len(self.ngram_overlap)}",
            f"- MinHash-similar pairs: {len(self.minhash_overlap)}",
            "",
            "## Overlapping document IDs",
            "",
        ]
        lines.extend(f"- `{doc_id}`" for doc_id in self.document_id_overlap) or [
            "- None"
        ]
        lines.extend(("", "## Exact text overlaps", ""))
        lines.extend(_pair_markdown(self.exact_overlap, include_ngrams=False))
        lines.extend(("", "## 13-gram overlaps", ""))
        lines.extend(_pair_markdown(self.ngram_overlap, include_ngrams=True))
        lines.extend(("", "## MinHash overlaps", ""))
        lines.extend(_pair_markdown(self.minhash_overlap, include_ngrams=False))
        lines.extend(
            (
                "",
                (
                    "MinHash is an approximate similarity screen; findings should be "
                    "reviewed against the underlying passages."
                ),
                "",
            )
        )
        return "\n".join(lines)


def evaluate_contamination(
    train_records: Iterable[ContaminationRecord],
    test_records: Iterable[ContaminationRecord],
    output_path: str | Path = Path("report/contamination.md"),
    minhash_threshold: float = 0.8,
    num_perm: int = 128,
) -> ContaminationReport:
    """Compare train/test records and write a Markdown contamination report."""
    if not 0.0 <= minhash_threshold <= 1.0:
        raise ValueError("minhash_threshold must be between 0 and 1")
    if num_perm < 1:
        raise ValueError("num_perm must be at least 1")
    train = tuple(train_records)
    test = tuple(test_records)
    if any(not record.doc_id for record in (*train, *test)):
        raise ValueError("record doc_id must not be empty")

    exact_overlap: list[OverlapPair] = []
    ngram_overlap: list[OverlapPair] = []
    minhash_overlap: list[OverlapPair] = []
    train_ngrams = [_ngrams(record.text, 13) for record in train]
    test_ngrams = [_ngrams(record.text, 13) for record in test]
    train_hashes = [_minhash(record.text, num_perm) for record in train]
    test_hashes = [_minhash(record.text, num_perm) for record in test]

    for train_index, train_record in enumerate(train):
        normalized_train = _normalize_exact(train_record.text)
        for test_index, test_record in enumerate(test):
            normalized_test = _normalize_exact(test_record.text)
            if normalized_train and normalized_train == normalized_test:
                exact_overlap.append(
                    OverlapPair(train_record.doc_id, test_record.doc_id, 1.0)
                )

            shared = train_ngrams[train_index] & test_ngrams[test_index]
            if shared:
                union = train_ngrams[train_index] | test_ngrams[test_index]
                ngram_overlap.append(
                    OverlapPair(
                        train_record.doc_id,
                        test_record.doc_id,
                        len(shared) / len(union),
                        len(shared),
                    )
                )

            has_train_tokens = bool(_TOKEN.search(train_record.text))
            has_test_tokens = bool(_TOKEN.search(test_record.text))
            similarity = (
                train_hashes[train_index].jaccard(test_hashes[test_index])
                if has_train_tokens and has_test_tokens
                else 0.0
            )
            if has_train_tokens and has_test_tokens and similarity >= minhash_threshold:
                minhash_overlap.append(
                    OverlapPair(train_record.doc_id, test_record.doc_id, similarity)
                )

    report = ContaminationReport(
        document_id_overlap=tuple(
            sorted(
                {record.doc_id for record in train} & {record.doc_id for record in test}
            )
        ),
        exact_overlap=tuple(exact_overlap),
        ngram_overlap=tuple(ngram_overlap),
        minhash_overlap=tuple(minhash_overlap),
        minhash_threshold=minhash_threshold,
    )
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(report.to_markdown(), encoding="utf-8")
    return report


def _ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    """Return case-folded contiguous word n-grams."""
    tokens = tuple(token.casefold() for token in _TOKEN.findall(text))
    return {tuple(tokens[index : index + n]) for index in range(len(tokens) - n + 1)}


def _minhash(text: str, num_perm: int) -> MinHash:
    """Create a stable MinHash signature over unique normalized words."""
    signature = MinHash(num_perm=num_perm, seed=_MINHASH_SEED)
    for token in sorted({token.casefold() for token in _TOKEN.findall(text)}):
        signature.update(token.encode("utf-8"))
    return signature


def _normalize_exact(text: str) -> str:
    """Normalize surrounding and repeated whitespace for exact-text comparison."""
    return " ".join(text.split())


def _pair_markdown(
    pairs: tuple[OverlapPair, ...],
    include_ngrams: bool,
) -> list[str]:
    """Format overlap pairs as concise Markdown bullets."""
    if not pairs:
        return ["- None"]
    if include_ngrams:
        return [
            f"- `{pair.train_id}` ↔ `{pair.test_id}` "
            f"(Jaccard {pair.similarity:.3f}; {pair.shared_ngrams} shared 13-grams)"
            for pair in pairs
        ]
    return [
        f"- `{pair.train_id}` ↔ `{pair.test_id}` (similarity {pair.similarity:.3f})"
        for pair in pairs
    ]
