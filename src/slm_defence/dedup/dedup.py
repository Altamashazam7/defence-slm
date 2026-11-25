"""Detect exact and near-duplicate document text and save a JSON report."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from datasketch import MinHash, MinHashLSH

_TOKEN = re.compile(r"\w+", re.UNICODE)
_SHINGLE_SIZE = 3
_MINHASH_SEED = 1


@dataclass(frozen=True)
class ExactDuplicate:
    """A document with byte-for-byte identical text to its canonical document."""

    doc_id: str
    duplicate_of: str
    checksum: str

    def to_dict(self) -> dict[str, str]:
        """Return this exact-duplicate record as JSON-compatible data."""
        return {
            "doc_id": self.doc_id,
            "duplicate_of": self.duplicate_of,
            "checksum": self.checksum,
        }


@dataclass(frozen=True)
class NearDuplicate:
    """A pair whose MinHash signatures estimate text similarity above threshold."""

    doc_id: str
    duplicate_of: str
    similarity_estimate: float

    def to_dict(self) -> dict[str, str | float]:
        """Return this near-duplicate record as JSON-compatible data."""
        return {
            "doc_id": self.doc_id,
            "duplicate_of": self.duplicate_of,
            "similarity_estimate": self.similarity_estimate,
        }


@dataclass(frozen=True)
class DuplicateReport:
    """Exact and near-duplicate findings for a set of documents."""

    documents_analyzed: int
    threshold: float
    exact_duplicates: tuple[ExactDuplicate, ...]
    near_duplicates: tuple[NearDuplicate, ...]

    def to_dict(self) -> dict[str, object]:
        """Return the duplicate report as JSON-compatible data."""
        return {
            "documents_analyzed": self.documents_analyzed,
            "threshold": self.threshold,
            "exact_duplicates": [
                duplicate.to_dict() for duplicate in self.exact_duplicates
            ],
            "near_duplicates": [
                duplicate.to_dict() for duplicate in self.near_duplicates
            ],
        }


def detect_duplicates(
    documents: Mapping[str, str],
    report_path: str | Path = Path("data/processed/duplicates.json"),
    threshold: float = 0.8,
    num_perm: int = 128,
) -> DuplicateReport:
    """Detect exact and MinHash near duplicates and save the findings as JSON.

    The lexicographically first document ID is used as the canonical record for
    exact matches. MinHash signatures use a fixed seed so results are repeatable.
    """
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be greater than 0 and at most 1")
    if num_perm <= 0:
        raise ValueError("num_perm must be positive")

    documents_by_text: dict[str, list[str]] = {}
    for doc_id, text in sorted(documents.items()):
        documents_by_text.setdefault(text, []).append(doc_id)

    exact_duplicates = tuple(
        ExactDuplicate(
            doc_id=doc_id,
            duplicate_of=canonical_id,
            checksum=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        )
        for text, doc_ids in documents_by_text.items()
        if len(doc_ids) > 1
        for canonical_id in [min(doc_ids)]
        for doc_id in sorted(doc_ids)
        if doc_id != canonical_id
    )

    canonical_documents = {
        min(doc_ids): text for text, doc_ids in documents_by_text.items()
    }
    signatures = {
        doc_id: _create_minhash(text, num_perm)
        for doc_id, text in sorted(canonical_documents.items())
    }
    lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
    near_duplicates: list[NearDuplicate] = []

    for doc_id, signature in signatures.items():
        candidates = sorted(lsh.query(signature))
        for candidate_id in candidates:
            similarity = signature.jaccard(signatures[candidate_id])
            if similarity >= threshold:
                near_duplicates.append(
                    NearDuplicate(
                        doc_id=doc_id,
                        duplicate_of=candidate_id,
                        similarity_estimate=similarity,
                    )
                )
        lsh.insert(doc_id, signature)

    report = DuplicateReport(
        documents_analyzed=len(documents),
        threshold=threshold,
        exact_duplicates=exact_duplicates,
        near_duplicates=tuple(near_duplicates),
    )
    destination = Path(report_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def _create_minhash(text: str, num_perm: int) -> MinHash:
    """Build a deterministic MinHash signature from normalized word shingles."""
    tokens = _TOKEN.findall(text.casefold())
    if len(tokens) >= _SHINGLE_SIZE:
        shingles = {
            " ".join(tokens[index : index + _SHINGLE_SIZE])
            for index in range(len(tokens) - _SHINGLE_SIZE + 1)
        }
    else:
        shingles = {" ".join(tokens)} if tokens else set()

    signature = MinHash(num_perm=num_perm, seed=_MINHASH_SEED)
    for shingle in sorted(shingles):
        signature.update(shingle.encode("utf-8"))
    return signature
