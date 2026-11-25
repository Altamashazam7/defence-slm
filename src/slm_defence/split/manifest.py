"""Build a scope-filtered manifest for extracted document text."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from slm_defence.scope_filter import filter_text
from slm_defence.split.split import DocumentSplit, split_for_doc_id


@dataclass(frozen=True)
class ManifestEntry:
    """Checksum and split assignment for one in-scope document."""

    doc_id: str
    split: DocumentSplit
    checksum: str
    scope_passed: bool

    def to_dict(self) -> dict[str, str | bool]:
        """Return this manifest entry as JSON-compatible data."""
        return {
            "doc_id": self.doc_id,
            "split": self.split,
            "checksum": self.checksum,
            "scope_passed": self.scope_passed,
        }


@dataclass(frozen=True)
class ScopeExclusion:
    """A document excluded from the manifest with scope-filter evidence."""

    doc_id: str
    categories: tuple[str, ...]
    matches: tuple[dict[str, str], ...]

    def to_dict(self) -> dict[str, object]:
        """Return this exclusion and its evidence as JSON-compatible data."""
        return {
            "doc_id": self.doc_id,
            "categories": list(self.categories),
            "matches": list(self.matches),
        }


@dataclass(frozen=True)
class ManifestResult:
    """Manifest entries and scope exclusions from one generation run."""

    entries: tuple[ManifestEntry, ...]
    exclusions: tuple[ScopeExclusion, ...]


def generate_manifest(
    documents: Mapping[str, str],
    manifest_path: str | Path = Path("data/processed/manifest.json"),
    exclusions_path: str | Path = Path("data/processed/scope_exclusions.json"),
) -> ManifestResult:
    """Write a manifest for scope-passing documents and log excluded documents.

    Each manifest record contains the document ID, stable split, SHA-256 text
    checksum, and a passing scope status. Excluded text is omitted from the
    manifest and recorded with its matching categories and phrases.
    """
    entries: list[ManifestEntry] = []
    exclusions: list[ScopeExclusion] = []

    for doc_id, text in sorted(documents.items()):
        scope_result = filter_text(text)
        if not scope_result.is_allowed:
            exclusions.append(
                ScopeExclusion(
                    doc_id=doc_id,
                    categories=tuple(
                        category.value for category in scope_result.categories
                    ),
                    matches=tuple(
                        {
                            "pattern_name": match.pattern_name,
                            "category": match.category.value,
                            "matched_text": match.matched_text,
                        }
                        for match in scope_result.matches
                    ),
                )
            )
            continue

        entries.append(
            ManifestEntry(
                doc_id=doc_id,
                split=split_for_doc_id(doc_id),
                checksum=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                scope_passed=True,
            )
        )

    _write_json(manifest_path, [entry.to_dict() for entry in entries])
    _write_json(
        exclusions_path,
        [exclusion.to_dict() for exclusion in exclusions],
    )
    return ManifestResult(tuple(entries), tuple(exclusions))


def _write_json(path: str | Path, data: object) -> None:
    """Create the destination directory and write formatted UTF-8 JSON."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
