"""Normalization helpers for exact glossary and acronym matching."""

from __future__ import annotations

import unicodedata

_HYPHENS = str.maketrans(
    {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2015": "-",
        "\u2212": "-",
    }
)


def normalize_exact(text: str) -> str:
    """Lowercase and normalize whitespace, hyphens, and punctuation for matching."""
    normalized = unicodedata.normalize("NFKC", text).lower().translate(_HYPHENS)
    normalized = "".join(
        " " if unicodedata.category(character).startswith("P") else character
        for character in normalized
    )
    return " ".join(normalized.split())
