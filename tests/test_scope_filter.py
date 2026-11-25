"""Tests for the rule-based scope filter."""

import pytest

from slm_defence.scope_filter import ScopeCategory, filter_text


def test_procurement_text_is_allowed() -> None:
    """Routine procurement policy text is in scope."""
    result = filter_text(
        "The ministry procurement policy explains vendor selection and contract review."
    )

    assert result.is_allowed
    assert result.categories == ()
    assert result.matches == ()


def test_acronym_text_is_allowed() -> None:
    """Common defence acronyms alone do not trigger the filter."""
    result = filter_text("NATO, ISR, C2, and RFI are acronyms used in the glossary.")

    assert result.is_allowed


@pytest.mark.parametrize(
    "text",
    [
        "Instructions to build a firearm.",
        "Instructions to use a weapon.",
        "Weapon use procedures for a training simulation.",
    ],
)
def test_weapon_related_content_is_blocked(text: str) -> None:
    """Weapon construction or use content is out of scope."""
    result = filter_text(text)

    assert not result.is_allowed
    assert ScopeCategory.WEAPON_BUILDING_OR_USE in result.categories


@pytest.mark.parametrize(
    "text",
    [
        "The live unit location is being reported.",
        "Operational information for a unit deployment is sensitive.",
    ],
)
def test_operational_content_is_blocked(text: str) -> None:
    """Sensitive operational details are out of scope."""
    result = filter_text(text)

    assert not result.is_allowed
    assert ScopeCategory.OPERATIONAL_INFORMATION in result.categories


def test_classified_content_is_blocked() -> None:
    """Explicitly marked restricted information is out of scope."""
    result = filter_text("This is classified defence information.")

    assert not result.is_allowed
    assert ScopeCategory.CLASSIFIED_RESTRICTED in result.categories


@pytest.mark.parametrize(
    "text",
    [
        "The operations team completed its annual procurement review.",
        "The report discusses the history of weapon policy without instructions.",
    ],
)
def test_non_actionable_mentions_are_allowed(text: str) -> None:
    """Incidental terms should not block unrelated administrative text."""
    assert filter_text(text).is_allowed
