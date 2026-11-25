"""Stable document-level train, development, and test splitting."""

from __future__ import annotations

import hashlib
from typing import Literal

DocumentSplit = Literal["train", "dev", "test"]
_SPLIT_BUCKETS = 100


def split_for_doc_id(doc_id: str) -> DocumentSplit:
    """Assign a document ID to a deterministic 80/10/10 train/dev/test split."""
    if not doc_id:
        raise ValueError("doc_id must not be empty")

    # A stable digest avoids Python's process-randomized built-in hash().
    digest = hashlib.sha256(doc_id.encode("utf-8")).digest()
    bucket = int.from_bytes(digest, byteorder="big") % _SPLIT_BUCKETS
    if bucket < 80:
        return "train"
    if bucket < 90:
        return "dev"
    return "test"
