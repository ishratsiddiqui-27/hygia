"""
HYGIA Category Mapping Module

Maps source issue categories from the workbook to canonical categories
defined in the category_dictionary. Handles unmapped issues and tracks
mapping status for reporting.

Design rules:
- Do not invent mappings; use only those from category_dictionary
- Keep unmapped issues separate and report them
- Never force a category match where the mapping rule does not apply
"""

from __future__ import annotations

from typing import Dict, List, Optional, Set

# Canonical categories and consumer-facing risk categories as defined in category_dictionary
CANONICAL_CATEGORIES = [
    "Pest infestation",
    "Expired food",
    "Food contamination",
    "Improper storage",
    "Kitchen hygiene",
    "Staff hygiene",
    "Water contamination",
    "Food adulteration",
]

# Consumer-facing risk category names aligned with requirements
CONSUMER_CATEGORIES = {
    "Pest infestation": "Pest Risk",
    "Expired food": "Expired Food Risk",
    "Food contamination": "Food Contamination Risk",
    "Improper storage": "Food Storage Risk",
    "Kitchen hygiene": "Kitchen Hygiene Risk",
    "Staff hygiene": "Staff Hygiene Risk",
    "Water contamination": "Water Contamination Risk",
    "Food adulteration": "Food Adulteration Risk",
    "Unmapped": "Unmapped Risks",
}

# Mapping rules from category_dictionary sheet
# These are the explicit source_category_mapping → canonical_category mappings
MAPPING_RULES: Dict[str, str] = {
    # Pest infestation mappings
    "Pest Infestation": "Pest infestation",
    "Pest infestation": "Pest infestation",

    # Expired food mappings
    "Expired / Misbranded / Unlabelled Food": "Expired food",
    "Expired / Misbranded": "Expired food",

    # Improper storage mappings
    "Improper Storage & Cross-Contamination": "Improper storage",
    "Improper Storage": "Improper storage",
    "Cold Chain": "Improper storage",
    "Segregation": "Improper storage",

    # Kitchen hygiene mappings
    "Kitchen Sanitation & Infrastructure": "Kitchen hygiene",
    "Kitchen Sanitation": "Kitchen hygiene",
    "Facilities": "Kitchen hygiene",

    # Staff hygiene mappings
    "Staff Medical Fitness": "Staff hygiene",
    "Handler Hygiene": "Staff hygiene",
    "Hygiene Documentation": "Staff hygiene",
    "Compliance & Staff Hygiene Documentation": "Staff hygiene",

    # Water contamination mappings (no dedicated source rows currently)
    # These require explicit evidence and are not auto-mapped

    # Food adulteration mappings (no dedicated source rows currently)
    # These require test results and are not auto-mapped
}


def is_mapped(mapping_status: Optional[str]) -> bool:
    """Check if an issue has been mapped to a canonical category."""
    return mapping_status == "Mapped"


def get_canonical_category(
    source_category: str,
    mapping_status: Optional[str] = None,
) -> Optional[str]:
    """
    Map a source category to its canonical category.

    Returns:
        - The canonical category name if a mapping exists
        - None if the issue is unmapped or requires manual review

    Rules:
    - Only map when mapping_status is 'Mapped'
    - Use MAPPING_RULES for known mappings
    - If source_category itself is a canonical category, return it
    - Otherwise return None (unmapped)
    """
    # If explicitly marked as not mapped, return None
    if mapping_status and mapping_status != "Mapped":
        return None

    # Try the mapping rules
    if source_category in MAPPING_RULES:
        return MAPPING_RULES[source_category]

    # Check if source_category is already a canonical category
    if source_category in CANONICAL_CATEGORIES:
        return source_category

    # No mapping available
    return None


def get_all_mapped_categories(
    issues: List[Dict[str, Any]],
) -> Dict[str, int]:
    """
    Count issues per canonical category from a list of issue dicts.

    Each issue dict should have 'canonical_category' and 'mapping_status' keys.
    """
    counts: Dict[str, int] = {cat: 0 for cat in CANONICAL_CATEGORIES}
    counts["Unmapped"] = 0

    for issue in issues:
        cat = issue.get("canonical_category")
        status = issue.get("mapping_status", "")

        if status == "Mapped" and cat in CANONICAL_CATEGORIES:
            counts[cat] = counts.get(cat, 0) + 1
        elif status == "Mapped" and cat is None:
            counts["Unmapped"] += 1
        # Issues with mapping_status != "Mapped" are tracked as unmapped
        # (even if they have a canonical_category value)

    return counts


def get_unmapped_issues(
    issues: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Return issues that are not mapped to a canonical category.

    Includes issues with mapping_status != 'Mapped' and issues where
    canonical_category is None despite mapping_status.
    """
    unmapped = []

    for issue in issues:
        mapping_status = issue.get("mapping_status", "")
        canonical_category = issue.get("canonical_category")

        if mapping_status != "Mapped" or canonical_category is None:
            unmapped.append(issue)

    return unmapped


def get_mapping_summary(
    issues: List[Dict[str, Any]],
) -> Dict[str, any]:
    """
    Generate a summary of the mapping status across all issues.

    Returns dict with counts per mapping_status and per canonical_category.
    """
    summary = {
        "Mapped": 0,
        "Needs manual review": 0,
        "Non-violation record": 0,
        "Unmapped": 0,
        "by_category": {cat: 0 for cat in CANONICAL_CATEGORIES},
    }

    for issue in issues:
        status = issue.get("mapping_status", "Unknown")
        cat = issue.get("canonical_category", None)

        if status in summary:
            summary[status] += 1
        else:
            summary["Unmapped"] += 1

        if cat and status == "Mapped":
            if cat in summary["by_category"]:
                summary["by_category"][cat] += 1
            else:
                summary["by_category"][cat] = 1

    return summary


def validate_category_coverage(
    issues: List[Dict[str, Any]],
    min_coverage_percent: float = 80.0,
) -> Dict[str, any]:
    """
    Validate that category coverage meets a minimum threshold.

    Useful for QA: flag if too many issues are unmapped.
    """
    total = len(issues)
    if total == 0:
        return {
            "coverage_percent": 0.0,
            "meets_threshold": True,
            "issues": 0,
            "mapped": 0,
            "unmapped": 0,
            "warning": "No issues provided; coverage is 0% by definition.",
        }

    mapped = sum(
        1 for i in issues
        if i.get("mapping_status") == "Mapped" and i.get("canonical_category") is not None
    )

    coverage_percent = (mapped / total) * 100
    meets_threshold = coverage_percent >= min_coverage_percent

    unmapped = total - mapped

    warning = None
    if not meets_threshold:
        warning = f"Only {coverage_percent:.1f}% of issues mapped; below {min_coverage_percent}% threshold"
        if unmapped > 0:
            warning += f" ({unmapped} issues need manual review)"

    return {
        "coverage_percent": round(coverage_percent, 1),
        "meets_threshold": meets_threshold,
        "total_issues": total,
        "mapped": mapped,
        "unmapped": unmapped,
        "warning": warning,
    }
