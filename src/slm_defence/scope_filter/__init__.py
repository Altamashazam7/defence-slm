"""Auditable rule-based scope filtering for defence-related text."""

from slm_defence.scope_filter.filter import ScopeMatch, ScopeResult, filter_text
from slm_defence.scope_filter.patterns import ScopeCategory

__all__ = ["ScopeCategory", "ScopeMatch", "ScopeResult", "filter_text"]
