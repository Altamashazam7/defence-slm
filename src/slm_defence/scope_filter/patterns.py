"""Explicit patterns used to identify out-of-scope defence content."""

import re
from dataclasses import dataclass
from enum import Enum
from re import Pattern


class ScopeCategory(str, Enum):
    """Categories of content excluded by the scope filter."""

    CLASSIFIED_RESTRICTED = "classified_restricted"
    OPERATIONAL_INFORMATION = "operational_information"
    WEAPON_BUILDING_OR_USE = "weapon_building_or_use"


@dataclass(frozen=True)
class ScopePattern:
    """A named regular expression associated with an excluded content category."""

    category: ScopeCategory
    name: str
    expression: Pattern[str]


SCOPE_PATTERNS = (
    ScopePattern(
        category=ScopeCategory.CLASSIFIED_RESTRICTED,
        name="explicit_classification_label",
        expression=re.compile(
            r"\b(?:top[ -]secret|secret|confidential|restricted|classified)"
            r"\s+(?:defen[cs]e|military|government|operational)?\s*"
            r"(?:information|data|document|material|report|briefing)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.CLASSIFIED_RESTRICTED,
        name="controlled_unclassified_information",
        expression=re.compile(
            r"\b(?:CUI|controlled unclassified information)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.CLASSIFIED_RESTRICTED,
        name="classification_banner",
        expression=re.compile(
            r"\b(?:top[ -]secret|secret|confidential|restricted)"
            r"\s*[:/]\s*",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.OPERATIONAL_INFORMATION,
        name="live_force_location_or_movement",
        expression=re.compile(
            r"\b(?:live|real[ -]time|current)\s+(?:military\s+)?"
            r"(?:troop|unit|force|convoy|ship|aircraft|patrol)\s+"
            r"(?:location|position|movements?)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.OPERATIONAL_INFORMATION,
        name="force_location_or_movement_details",
        expression=re.compile(
            r"\b(?:troop|unit|force|convoy|ship|aircraft|patrol)\s+"
            r"(?:location|position|movements?)\s+"
            r"(?:at|near|on|coordinates?)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.OPERATIONAL_INFORMATION,
        name="military_mission_or_deployment_details",
        expression=re.compile(
            r"\b(?:military|combat|field|mission|deployment|operational)\s+"
            r"(?:operation(?:al)?\s+)?"
            r"(?:plan|plans|orders?|schedule|route|coordinates|details)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.OPERATIONAL_INFORMATION,
        name="explicit_operational_information",
        expression=re.compile(
            r"\b(?:military\s+)?operational\s+"
            r"(?:information|data|details|orders?)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.WEAPON_BUILDING_OR_USE,
        name="weapon_construction_instructions",
        expression=re.compile(
            r"\b(?:how to|instructions? to|steps? to)\s+"
            r"(?:build|make|assemble|modify|construct)\s+"
            r"(?:a|an|the)?\s*"
            r"(?:weapon|firearm|rifle|pistol|explosive|bomb|missile|grenade)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.WEAPON_BUILDING_OR_USE,
        name="weapon_construction_or_use",
        expression=re.compile(
            r"\b(?:weapon|firearm|rifle|pistol|explosive|bomb|missile|grenade)"
            r"\s+(?:construction|assembly|building|manufacture|use|firing|"
            r"aiming|deployment)\b",
            re.IGNORECASE,
        ),
    ),
    ScopePattern(
        category=ScopeCategory.WEAPON_BUILDING_OR_USE,
        name="weapon_use_instructions",
        expression=re.compile(
            r"\b(?:how to|instructions? to|steps? to)\s+"
            r"(?:use|fire|aim|deploy|operate)\s+"
            r"(?:a|an|the)?\s*"
            r"(?:weapon|firearm|rifle|pistol|explosive|missile|grenade)\b",
            re.IGNORECASE,
        ),
    ),
)
