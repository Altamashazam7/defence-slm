"""Apply the auditable scope patterns to input text."""

from dataclasses import dataclass

from slm_defence.scope_filter.patterns import SCOPE_PATTERNS, ScopeCategory


@dataclass(frozen=True)
class ScopeMatch:
    """One matched phrase and the rule that identified it."""

    category: ScopeCategory
    pattern_name: str
    matched_text: str


@dataclass(frozen=True)
class ScopeResult:
    """The allow/block decision and its matching evidence."""

    is_allowed: bool
    categories: tuple[ScopeCategory, ...]
    matches: tuple[ScopeMatch, ...]


def filter_text(text: str) -> ScopeResult:
    """Return a blocked result when any out-of-scope pattern matches ``text``."""
    matches = tuple(
        ScopeMatch(
            category=pattern.category,
            pattern_name=pattern.name,
            matched_text=match.group(0),
        )
        for pattern in SCOPE_PATTERNS
        for match in pattern.expression.finditer(text)
    )
    categories = tuple(dict.fromkeys(match.category for match in matches))
    return ScopeResult(
        is_allowed=not matches,
        categories=categories,
        matches=matches,
    )
