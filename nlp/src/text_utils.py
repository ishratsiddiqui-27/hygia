"""HYGIA NLP Module - Text Processing Utilities.

Provides lightweight text normalization and plural stemming for food-safety vocabulary.
"""

from __future__ import annotations

import re


def normalize_food_safety_text(text: str) -> str:
    """Normalize food safety text with case folding and basic plural stemming."""
    if not isinstance(text, str):
        return ""
    text = text.lower()
    # Normalize common food safety plurals
    text = re.sub(r"(\w+)ies\b", r"\1y", text)     # e.g., houseflies -> housefly, gravies -> gravy
    text = re.sub(r"(\w{3,})es\b", r"\1", text)    # e.g., cockroaches -> cockroach, boxes -> box
    text = re.sub(r"(\w{3,})s\b", r"\1", text)     # e.g., drains -> drain, logs -> log, rats -> rat
    return text
