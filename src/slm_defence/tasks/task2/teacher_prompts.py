"""Prompt construction for manually or externally produced teacher summaries."""

from __future__ import annotations


def build_teacher_prompt(source_text: str) -> str:
    """Build instructions and source text for a factual Task 2 summary."""
    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("source_text must be a non-empty string")

    return (
        "Write a factual summary of the source passage in 100-200 words. "
        "Do not add any facts that are not stated in the passage. Preserve "
        "numbers and dates exactly as written. Use a concise, neutral "
        "defence-domain style. Return only the summary, without a preamble.\n\n"
        f"Source passage:\n{source_text.strip()}\n\n"
        "Summary:"
    )
