"""
Searching / fuzzy-matching helpers.
Converts a user-supplied query string into the canonical script name stored in the registry.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from .exceptions import ScriptNotFoundError
from .registry import get_entry, get_script_names

def _normalize(text: str) -> str:
    """Strip hyphens, underscores, spaces and lower-case."""
    return re.sub(r"[-_\s]", "", text.lower())

def match_query(query: str) -> str:
    """
    Resolve *query* to a canonical script name using a priority ladder:

    1. Exact name match
    2. Exact alias match
    3. Normalised exact name match
    4. Normalised exact alias match
    5. Partial normalised name match (unique)
    6. Fuzzy name match (score ≥ 0.70)

    Raises :exc:`ScriptNotFoundError` if nothing qualifies.
    """
    names = get_script_names()
    norm_query = _normalize(query)

    # 1 – Exact name
    if query in names:
        return query

    # 2 – Exact alias
    for name in names:
        if query in get_entry(name).alias:
            return name

    # 3 – Normalised name
    for name in names:
        if _normalize(name) == norm_query:
            return name

    # 4 – Normalised alias
    for name in names:
        for alias in get_entry(name).alias:
            if _normalize(alias) == norm_query:
                return name

    # 5 – Partial normalised name (must be unique)
    partials = [n for n in names if norm_query in _normalize(n)]
    if len(partials) == 1:
        return partials[0]

    # 6 – Fuzzy
    best_name, best_score = None, 0.0
    for name in names:
        score = SequenceMatcher(None, norm_query, _normalize(name)).ratio()
        if score > best_score:
            best_score, best_name = score, name

    if best_score >= 0.70 and best_name is not None:
        return best_name

    raise ScriptNotFoundError(f"No match found for '{query}' in the registry.")