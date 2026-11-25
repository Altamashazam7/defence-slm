"""Tests for stable splitting and scope-aware manifest generation."""

import hashlib
import json
from pathlib import Path

from slm_defence.split import generate_manifest, split_for_doc_id


def test_split_is_deterministic_and_uses_only_doc_id(tmp_path: Path) -> None:
    """Repeated IDs have a stable assignment independent of document content."""
    first = split_for_doc_id("stable-document-id")
    assert split_for_doc_id("stable-document-id") == first

    manifest_result = generate_manifest(
        {"stable-document-id": "Different content does not affect the split."},
        manifest_path=tmp_path / "manifest.json",
        exclusions_path=tmp_path / "exclusions.json",
    )
    assert manifest_result.entries[0].split == first


def test_manifest_includes_checksum_and_excludes_blocked_documents(
    tmp_path: Path,
) -> None:
    """Allowed documents are manifested; scope failures are logged separately."""
    manifest_path = tmp_path / "processed" / "manifest.json"
    exclusions_path = tmp_path / "processed" / "scope_exclusions.json"
    allowed_text = "Procurement guidance explains the review process."
    blocked_text = "This is classified defence information."

    result = generate_manifest(
        {"allowed-doc": allowed_text, "blocked-doc": blocked_text},
        manifest_path=manifest_path,
        exclusions_path=exclusions_path,
    )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    exclusions = json.loads(exclusions_path.read_text(encoding="utf-8"))
    assert len(manifest) == 1
    assert manifest[0] == {
        "doc_id": "allowed-doc",
        "split": split_for_doc_id("allowed-doc"),
        "checksum": hashlib.sha256(allowed_text.encode("utf-8")).hexdigest(),
        "scope_passed": True,
    }
    assert result.exclusions[0].doc_id == "blocked-doc"
    assert exclusions[0]["categories"] == ["classified_restricted"]
