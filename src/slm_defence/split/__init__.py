"""Stable document splitting and manifest generation."""

from slm_defence.split.manifest import ManifestEntry, ManifestResult, generate_manifest
from slm_defence.split.split import DocumentSplit, split_for_doc_id

__all__ = [
    "DocumentSplit",
    "ManifestEntry",
    "ManifestResult",
    "generate_manifest",
    "split_for_doc_id",
]
