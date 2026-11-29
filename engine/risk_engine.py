"""
HYGIA Food-Safety Risk Assessment Engine

Transparent, deterministic, rule-based risk scoring.
No supervised ML models. All calculations are explicit and auditable.

Key design principles:
- Missing data does not mean zero risk
- Do not treat unverified reports as confirmed violations
- Qualified-use records handled conservatively
- Corrective actions reduce current risk but don't erase history
- Official score_pct kept separate from HYGIA risk score
- Never describe HYGIA score as FSSAI rating or probability of illness
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from engine.categories import CANONICAL_CATEGORIES, CONSUMER_CATEGORIES

import pandas as pd


class RiskLevel(Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    CRITICAL = "Critical"


class IssueSeverity(Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class VerificationStatus(Enum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    DISPUTED = "disputed"
    DO_NOT_PUBLISH = "do_not_publish"


@dataclass
class IssueRecord:
    """Represents a single issue from the inspection database."""
    record_id: str
    inspection_key: str
    issue_category: str
    issue_tag: str
    issue_severity: str
    verification_status: str
    corrective_action_status: Optional[str]
    corrective_action_date: Optional[date]
    repeat_issue_count_90d: int
    publication_eligibility: str
    canonical_category: Optional[str] = None
    mapping_status: Optional[str] = None


@dataclass
class InspectionEvent:
    """Represents a single inspection event."""
    inspection_key: str
    restaurant_id: str
    restaurant_name: str
    branch_locality: str
    city: str
    latitude: float
    longitude: float
    fssai_license_no: Optional[str]
    inspection_date: date
    inspection_type: str
    official_score_pct: float
    hygiene_status: str
    verification_status: str
    verified_by: Optional[str]
    evidence_url: Optional[str]
    corrective_action_status: str
    corrective_action_date: Optional[date]
    repeat_issue_count_90d: int
    branch_match_confidence: float
    data_is_synthetic: bool
    event_level_conflict_review: Optional[str]
    publication_eligibility: str


@dataclass
class RiskAssessment:
    """Complete risk assessment result for a restaurant or inspection."""
    inspection_key: str
    restaurant_id: str
    restaurant_name: str
    overall_risk_score: float  # 0-100
    risk_level: RiskLevel
    category_scores: Dict[str, Optional[float]]  # None means no verified evidence
    data_coverage_percent: float  # % canonical categories with linked records
    main_contributing_factors: List[str]
    assessment_timestamp: datetime
    total_issues: int
    mapped_issues: int
    unmapped_issues: int
    verified_violations: int
    unverified_reports: int
    assessment_status: str = "assessed"
    coverage_basis: str = ""
    mapped_issue_coverage_percent: float = 0.0
    category_evidence: Dict[str, str] = field(default_factory=dict)
    inspection_age_days: Optional[int] = None
    score_components: Dict[str, float] = field(default_factory=dict)


@dataclass
class CategoryWeights:
    """Weights for different risk factors within the calculation."""
    severity_weight: float = 1.0
    recency_weight: float = 1.0
    repeat_weight: float = 1.0
    corrective_action_weight: float = 1.0
    publication_eligibility_weight: float = 1.0


class RiskCategory(Enum):
    PEST = "Pest Risk"
    EXPIRED_FOOD = "Expired Food Risk"
    CONTAMINATION = "Food Contamination Risk"
    STORAGE = "Food Storage Risk"
    KITCHEN = "Kitchen Hygiene Risk"
    STAFF = "Staff Hygiene Risk"
    WATER = "Water Contamination Risk"
    ADULTERATION = "Food Adulteration Risk"
    UNMAPPED = "Unmapped Risks"

# Severity scoring: Low=5, Medium=15, High=30, Critical=45
SEVERITY_SCORES = {
    IssueSeverity.LOW.value: 5,
    IssueSeverity.MEDIUM.value: 15,
    IssueSeverity.HIGH.value: 30,
    IssueSeverity.CRITICAL.value: 45,
}

# Risk score categories
RISK_THRESHOLDS = {
    RiskLevel.LOW: (0, 25),
    RiskLevel.MODERATE: (26, 50),
    RiskLevel.HIGH: (51, 75),
    RiskLevel.CRITICAL: (76, 100),
}


def parse_severity(sev: str) -> IssueSeverity:
    """Parse a severity string into an IssueSeverity enum."""
    try:
        return IssueSeverity(sev)
    except ValueError:
        return IssueSeverity.MEDIUM  # default fallback


def parse_verification_status(status: str) -> VerificationStatus:
    """Parse verification status string."""
    try:
        return VerificationStatus(status.lower())
    except ValueError:
        return VerificationStatus.UNVERIFIED


def is_publication_eligible(eligibility: str) -> bool:
    """Check if an issue is publication eligible."""
    normalized = eligibility.strip().lower().replace("_", " ").replace("-", " ")
    return not ("do not publish" in normalized or normalized in {"ineligible", "not eligible"})


def has_corrective_action(corrective_action_status: Optional[str]) -> bool:
    """Return true only for a completed/verified corrective action."""
    if corrective_action_status is None:
        return False
    normalized = corrective_action_status.strip().lower().replace("_", " ")
    return normalized in {"complete", "completed", "verified", "closed", "resolved", "done"}


def has_verified_violation(issue: IssueRecord) -> bool:
    """
    Determine if an issue represents a verified violation.

    Rules:
    - Exclude records marked Do not publish as verified from confirmed-violation scoring
    - Do not treat unverified reports as confirmed violations
    - Only verified violations contribute to risk scoring
    """
    verif = parse_verification_status(issue.verification_status)

    # Do not publish as verified = not a confirmed violation
    if verif == VerificationStatus.DO_NOT_PUBLISH:
        return False

    # Unverified reports are not confirmed violations
    if verif == VerificationStatus.UNVERIFIED:
        return False

    # Disputed reports are not confirmed violations
    if verif == VerificationStatus.DISPUTED:
        return False

    # Verified violations
    if verif == VerificationStatus.VERIFIED:
        return True

    return False


def calculate_severity_score(issue: IssueRecord) -> float:
    """Calculate the severity-based score component for a single issue."""
    severity = parse_severity(issue.issue_severity)
    base_score = SEVERITY_SCORES.get(severity.value, 15)  # default to Medium

    # Verified violations only; unverified/disputed get reduced score
    if not has_verified_violation(issue):
        base_score *= 0.3  # heavily discount unverified reports

    return base_score


def calculate_recency_penalty(inspection_date: date, today: date = None) -> float:
    """
    Calculate recency penalty.

    - Inspection within 3 months: no penalty (0)
    - Inspection 3-12 months old: -5 points
    - Inspection 1-2 years old: -10 points
    - Inspection > 2 years old: -15 points

    Return value is subtracted from the total score.
    """
    if today is None:
        today = date.today()

    delta_days = max(0, (today - inspection_date).days)

    if delta_days <= 90:
        return 0.0
    elif delta_days <= 365:
        return 5.0
    elif delta_days <= 730:
        return 10.0
    else:
        return 15.0


def calculate_repeat_bonus(repeat_issue_count_90d: int, has_repeat: bool = False) -> float:
    """
    Calculate repeat violation bonus.

    +5 per repeat issue within 90 days, capped at +20.
    """
    if not has_repeat and repeat_issue_count_90d == 0:
        return 0.0

    # Base bonus on repeat count, capped at 20
    bonus = min(repeat_issue_count_90d * 5, 20.0)
    return bonus


def calculate_corrective_action_reduction(
    corrective_action_status: Optional[str],
    corrective_action_date: Optional[date],
    inspection_date: date,
) -> float:
    """
    Calculate reduction from corrective action.

    -10 if corrective action taken and verified, but only for recent inspections.
    The reduction is proportional to how recent the corrective action was.
    """
    if corrective_action_status is None or corrective_action_date is None:
        return 0.0

    # If corrective action was taken, apply reduction
    # Full -10 if corrective action within 3 months of inspection
    # Reduced -5 if corrective action > 3 months after inspection
    delta_days = (corrective_action_date - inspection_date).days
    if delta_days < 0:
        return 0.0

    if delta_days <= 90:
        return 10.0  # full reduction for recent corrective action
    elif delta_days <= 365:
        return 7.0  # partial reduction
    else:
        return 5.0  # minimal reduction for old corrective action


def calculate_publication_penalty(publication_eligibility: str) -> float:
    """
    Calculate penalty for issues not publication eligible.

    +10 penalty if "Do not publish as verified".
    This means the issue was deemed unsuitable for publication,
    suggesting serious concern that couldn't be verified for public release.
    """
    if not is_publication_eligible(publication_eligibility):
        return 10.0
    return 0.0


def map_source_to_canonical(
    source_category: str,
    mapping_status: str,
) -> Optional[str]:
    """
    Map a source category to a canonical category.

    Uses the category_dictionary mappings. If mapping_status is not 'Mapped',
    the issue remains unmapped and is tracked separately.
    """
    # Mapping rules from category_dictionary
    mapping_rules = {
        "Pest Infestation": "Pest infestation",
        "Pest infestation": "Pest infestation",
        "Expired / Misbranded / Unlabelled Food": "Expired food",
        "Expired / Misbranded": "Expired food",
        "Improper Storage & Cross-Contamination": "Improper storage",
        "Improper Storage": "Improper storage",
        "Cold Chain": "Improper storage",
        "Segregation": "Improper storage",
        "Kitchen Sanitation & Infrastructure": "Kitchen hygiene",
        "Kitchen Sanitation": "Kitchen hygiene",
        "Facilities": "Kitchen hygiene",
        "Staff Medical Fitness": "Staff hygiene",
        "Handler Hygiene": "Staff hygiene",
        "Hygiene Documentation": "Staff hygiene",
        "Water Testing - Failed": "Water contamination",
        "Contaminated Water": "Water contamination",
        "Adulteration - Suspected": "Food adulteration",
        "Adulteration": "Food adulteration",
    }

    if mapping_status == "Mapped" and source_category in mapping_rules:
        return mapping_rules[source_category]

    # Check canonical category directly
    if source_category in CANONICAL_CATEGORIES:
        return source_category

    return None


def determine_risk_level(score: float) -> RiskLevel:
    """Determine risk level from a numerical score (0-100)."""
    for level, (low, high) in RISK_THRESHOLDS.items():
        if low <= score <= high:
            return level
    # Default to Low if somehow out of range
    return RiskLevel.LOW


# ── Core Engine ──────────────────────────────────────────────────────────────

def compute_hygia_risk_score(
    issues: List[IssueRecord],
    inspection_date: date,
    today: date = None,
    weights: CategoryWeights = CategoryWeights(),
) -> Tuple[float, RiskLevel, Dict[str, float], Dict[str, Any]]:
    """
    Compute the overall HYGIA risk score (0-100) from a list of IssueRecords.

    Returns:
        (overall_score, overall_risk_level, category_scores, metadata)

    Formula:
        min(100, max(0, 25 + verified category contributions - inspection-age penalty))

    Category contributions include severity, repeat bonus (capped at 20 overall),
    publication eligibility penalty, and verified corrective-action reductions.
    Inspection age is applied once to the overall score, not once per category.
    Unverified, disputed, and unmapped reports do not increase confirmed risk.
    """
    if today is None:
        today = date.today()

    if not issues:
        # No issues: still report minimum risk with data coverage indicator
        return 25.0, RiskLevel.LOW, {}, {
            "note": "No issue records provided; risk score at floor of 25",
            "total_issues": 0,
            "mapped_issues": 0,
            "unmapped_issues": 0,
            "data_coverage_percent": 0.0,
            "mapped_issue_coverage_percent": 0.0,
            "data_coverage_basis": "No linked issue records; no canonical categories have issue evidence.",
            "assessment_status": "insufficient_evidence",
            "inspection_age_days": max(0, (today - inspection_date).days),
            "score_components": {"baseline": 25.0, "verified_incident_contributions": 0.0, "recency_adjustment": 0.0, "uncapped_total": 25.0, "final_score": 25.0},
        }

    # Separate mapped vs unmapped issues
    mapped_issues = [i for i in issues if i.canonical_category in CANONICAL_CATEGORIES]
    unmapped_issues = [i for i in issues if i.canonical_category not in CANONICAL_CATEGORIES]

    # Mapping coverage is not overall evidence coverage. Report the share of
    # canonical categories represented by source issue records; missing categories
    # are explicitly not interpreted as safe.
    total_issues = len(issues)
    mapped_count = len(mapped_issues)
    mapped_issue_coverage = (mapped_count / total_issues * 100) if total_issues > 0 else 0
    represented_categories = {i.canonical_category for i in mapped_issues}
    data_coverage = len(represented_categories) / len(CANONICAL_CATEGORIES) * 100
    coverage_basis = (
        f"{len(represented_categories)} of {len(CANONICAL_CATEGORIES)} canonical categories have linked issue records; "
        "a category with no record is not evidence of safety."
    )

    # ── 1. Severity component ────────────────────────────────────────────
    # Only count verified violations
    verified_issues = [i for i in mapped_issues if has_verified_violation(i)]
    unverified_issues = [i for i in mapped_issues if not has_verified_violation(i)]

    severity_score = sum(calculate_severity_score(i) for i in verified_issues)

    # Unverified reports include unverified mapped issues and all unmapped issues
    unverified_count = len(unverified_issues) + len(unmapped_issues)

    # ── 2. Repeat violations component ───────────────────────────────────
    repeat_by_issue = {
        i.record_id: calculate_repeat_bonus(i.repeat_issue_count_90d, i.repeat_issue_count_90d > 0)
        for i in verified_issues
    }
    repeat_bonus_raw = sum(repeat_by_issue.values())
    repeat_bonus = min(repeat_bonus_raw, 20.0)

    # ── 3. Corrective action reduction ───────────────────────────────────
    corrective_reduction = sum(
        calculate_corrective_action_reduction(
            i.corrective_action_status,
            i.corrective_action_date,
            inspection_date,
        )
        for i in verified_issues
        if has_corrective_action(i.corrective_action_status)
    )

    # ── 4. Publication eligibility penalty ───────────────────────────────
    publication_penalty = sum(
        calculate_publication_penalty(i.publication_eligibility)
        for i in verified_issues
    )

    # ── 5. Inspection-age adjustment, applied once per assessment ─────────

    recency_penalty = calculate_recency_penalty(inspection_date, today)

    # ── 6. Category-wise scores ──────────────────────────────────────────
    category_scores: Dict[str, Optional[float]] = {}

    # Keep absent and unverified categories distinct from verified zero risk.
    category_issues: Dict[str, List[IssueRecord]] = {}
    category_evidence: Dict[str, str] = {}
    for cat in CANONICAL_CATEGORIES:
        observed = [i for i in mapped_issues if i.canonical_category == cat]
        if any(has_verified_violation(i) for i in observed):
            evidence_status = "verified"
        elif observed:
            evidence_status = "under_review"
        else:
            evidence_status = "no_records"
        category_evidence[CONSUMER_CATEGORIES.get(cat, cat)] = evidence_status

    for i in verified_issues:
        cat = i.canonical_category or "Unmapped"
        if cat not in category_issues:
            category_issues[cat] = []
        category_issues[cat].append(i)

    # Calculate per-category verified contributions. Baseline and recency are
    # global terms and are applied exactly once to the overall score.
    verified_mapped_count = len(verified_issues)
    effective_corrective_reduction = (corrective_reduction / max(verified_mapped_count, 1)) * 0.5
    for cat in CANONICAL_CATEGORIES:
        consumer_cat = CONSUMER_CATEGORIES.get(cat, cat)
        cat_issues = category_issues.get(cat, [])
        if cat_issues:
            cat_score = sum(calculate_severity_score(i) for i in cat_issues)
            cat_repeat_raw = sum(repeat_by_issue.get(i.record_id, 0.0) for i in cat_issues)
            cat_repeat = cat_repeat_raw * repeat_bonus / repeat_bonus_raw if repeat_bonus_raw else 0.0
            cat_pub_penalty = sum(
                calculate_publication_penalty(i.publication_eligibility)
                for i in cat_issues
            )
            category_corrective = effective_corrective_reduction * len(cat_issues) / max(verified_mapped_count, 1)
            raw_score = cat_score + cat_repeat + cat_pub_penalty - category_corrective
            category_scores[consumer_cat] = max(0.0, min(100.0, raw_score))
        else:
            category_scores[consumer_cat] = None

    # Add unmapped category if there are unmapped issues
    if unmapped_issues:
        # Unmapped records cannot be assigned to a risk category or increase
        # confirmed category/overall scores until their mapping is reviewed.
        unmapped_name = CONSUMER_CATEGORIES.get("Unmapped", "Unmapped Risks")
        category_scores[unmapped_name] = None
        category_evidence[unmapped_name] = "under_review"

    # ── 7. Overall score: baseline + category contributions - age ─────────
    category_contribution_total = sum(score or 0.0 for score in category_scores.values())
    raw_overall = 25.0 + category_contribution_total - recency_penalty

    # Clamp to 0-100
    overall_score = max(0.0, min(100.0, raw_overall))

    # ── 8. Main contributing factors ─────────────────────────────────────
    factors = []

    if severity_score > 10:
        factors.append(f"High severity violations ({severity_score:.1f} points)")
    elif severity_score > 0:
        factors.append(f"Moderate severity violations ({severity_score:.1f} points)")

    if repeat_bonus > 0:
        factors.append(f"Repeated violations ({repeat_bonus:.1f} points)")

    if publication_penalty > 0:
        factors.append(f"Publication ineligibility penalty ({publication_penalty:.1f} points)")

    inspection_age_days = max(0, (today - inspection_date).days)
    if recency_penalty > 0:
        factors.append(f"Inspection age adjustment: -{recency_penalty:.0f} points ({inspection_age_days} days since inspection)")

    if corrective_reduction > 0:
        factors.append(f"Corrective action taken (-{corrective_reduction:.1f} points)")

    assessment_status = "assessed" if verified_issues else "insufficient_evidence"
    if not verified_issues:
        factors.insert(0, "No verified incidents; available reports remain under review.")
    elif not factors:
        factors.append("No significant risk factors identified")

    # ── 9. Metadata ──────────────────────────────────────────────────────
    metadata = {
        "note": "Deterministic rule-based calculation; no ML model involved",
        "total_issues": total_issues,
        "mapped_issues": mapped_count,
        "unmapped_issues": len(unmapped_issues),
        "verified_violations": len(verified_issues),
        "unverified_reports": unverified_count,
        "repeat_bonus": repeat_bonus,
        "data_coverage_percent": round(data_coverage, 1),
        "mapped_issue_coverage_percent": round(mapped_issue_coverage, 1),
        "data_coverage_basis": coverage_basis,
        "category_evidence": category_evidence,
        "assessment_status": assessment_status,
        "inspection_age_days": inspection_age_days,
        "score_components": {
            "baseline": 25.0,
            "verified_incident_contributions": round(category_contribution_total, 1),
            "recency_adjustment": -recency_penalty,
            "uncapped_total": round(raw_overall, 1),
            "final_score": round(overall_score, 1),
        },
        "main_contributing_factors": factors,
        "calculation_timestamp": datetime.now().isoformat(),
    }

    overall_risk_level = determine_risk_level(overall_score)

    return overall_score, overall_risk_level, category_scores, metadata


def assess_restaurant(
    inspection: InspectionEvent,
    issues: List[IssueRecord],
    today: date = None,
) -> RiskAssessment:
    """
    Produce a full RiskAssessment for a restaurant/inspection.

    Combines inspection-level data with issue-level records.
    """
    if today is None:
        today = date.today()

    # Filter issues for this inspection key
    inspection_issues = [i for i in issues if i.inspection_key == inspection.inspection_key]

    # Compute risk score
    overall_score, overall_level, category_scores, metadata = compute_hygia_risk_score(
        issues=inspection_issues,
        inspection_date=inspection.inspection_date,
        today=today,
    )

    # Determine main contributing factors from metadata
    factors = metadata.get("main_contributing_factors", [])
    if isinstance(factors, list) and factors:
        main_factors = factors[:3]  # top 3
    else:
        main_factors = []

    # Count verified violations and unverified reports
    verified_violations = metadata.get("verified_violations", 0)
    unverified_reports = metadata.get("unverified_reports", 0)

    # Data coverage
    data_coverage = metadata.get("data_coverage_percent", 0.0)

    assessment = RiskAssessment(
        inspection_key=inspection.inspection_key,
        restaurant_id=inspection.restaurant_id,
        restaurant_name=inspection.restaurant_name,
        overall_risk_score=round(overall_score, 1),
        risk_level=overall_level,
        category_scores={k: round(v, 1) if v is not None else None for k, v in category_scores.items()},
        data_coverage_percent=round(data_coverage, 1),
        main_contributing_factors=main_factors,
        assessment_timestamp=datetime.now(),
        total_issues=metadata.get("total_issues", len(inspection_issues)),
        mapped_issues=metadata.get("mapped_issues", 0),
        unmapped_issues=metadata.get("unmapped_issues", 0),
        verified_violations=verified_violations,
        unverified_reports=unverified_reports,
        assessment_status=metadata.get("assessment_status", "assessed"),
        coverage_basis=metadata.get("data_coverage_basis", ""),
        mapped_issue_coverage_percent=metadata.get("mapped_issue_coverage_percent", 0.0),
        category_evidence=metadata.get("category_evidence", {}),
        inspection_age_days=metadata.get("inspection_age_days"),
        score_components=metadata.get("score_components", {}),
    )

    return assessment


# ── Test Helpers ─────────────────────────────────────────────────────────────

def create_issue_record(
    record_id: str,
    inspection_key: str,
    issue_category: str,
    issue_tag: str,
    issue_severity: str,
    verification_status: str = "verified",
    corrective_action_status: Optional[str] = None,
    corrective_action_date: Optional[date] = None,
    repeat_issue_count_90d: int = 0,
    publication_eligibility: str = "eligible",
    canonical_category: Optional[str] = None,
    mapping_status: Optional[str] = None,
) -> IssueRecord:
    """Helper to create an IssueRecord for testing."""
    return IssueRecord(
        record_id=record_id,
        inspection_key=inspection_key,
        issue_category=issue_category,
        issue_tag=issue_tag,
        issue_severity=issue_severity,
        verification_status=verification_status,
        corrective_action_status=corrective_action_status,
        corrective_action_date=corrective_action_date,
        repeat_issue_count_90d=repeat_issue_count_90d,
        publication_eligibility=publication_eligibility,
        canonical_category=canonical_category,
        mapping_status=mapping_status,
    )


def create_inspection_event(
    inspection_key: str,
    restaurant_id: str,
    restaurant_name: str,
    branch_locality: str,
    city: str,
    latitude: float,
    longitude: float,
    fssai_license_no: Optional[str],
    inspection_date: date,
    inspection_type: str = "Routine",
    official_score_pct: float = 0.0,
    hygiene_status: str = "Unknown",
    verification_status: str = "verified",
    verified_by: Optional[str] = None,
    evidence_url: Optional[str] = None,
    corrective_action_status: str = "none",
    corrective_action_date: Optional[date] = None,
    repeat_issue_count_90d: int = 0,
    branch_match_confidence: float = 1.0,
    data_is_synthetic: bool = False,
    event_level_conflict_review: Optional[str] = None,
    publication_eligibility: str = "eligible",
) -> InspectionEvent:
    """Helper to create an InspectionEvent for testing."""
    from datetime import date
    return InspectionEvent(
        inspection_key=inspection_key,
        restaurant_id=restaurant_id,
        restaurant_name=restaurant_name,
        branch_locality=branch_locality,
        city=city,
        latitude=latitude,
        longitude=longitude,
        fssai_license_no=fssai_license_no,
        inspection_date=inspection_date,
        inspection_type=inspection_type,
        official_score_pct=official_score_pct,
        hygiene_status=hygiene_status,
        verification_status=verification_status,
        verified_by=verified_by,
        evidence_url=evidence_url,
        corrective_action_status=corrective_action_status,
        corrective_action_date=corrective_action_date,
        repeat_issue_count_90d=repeat_issue_count_90d,
        branch_match_confidence=branch_match_confidence,
        data_is_synthetic=data_is_synthetic,
        event_level_conflict_review=event_level_conflict_review,
        publication_eligibility=publication_eligibility,
    )


# ── Example Usage ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    """Example: Compute risk score for a sample restaurant."""
    import datetime

    # Sample: restaurant with some verified violations
    issues = [
        create_issue_record(
            record_id="I1",
            inspection_key="INS-001",
            issue_category="Improper Storage",
            issue_tag="Cold chain violation",
            issue_severity="High",
            verification_status="verified",
            corrective_action_status="completed",
            corrective_action_date=datetime.date(2024, 6, 1),
            repeat_issue_count_90d=2,
            publication_eligibility="eligible",
            canonical_category="Improper storage",
            mapping_status="Mapped",
        ),
        create_issue_record(
            record_id="I2",
            inspection_key="INS-001",
            issue_category="Pest Infestation",
            issue_tag="Rodent activity",
            issue_severity="Medium",
            verification_status="verified",
            corrective_action_status="pending",
            repeat_issue_count_90d=0,
            publication_eligibility="eligible",
            canonical_category="Pest infestation",
            mapping_status="Mapped",
        ),
        create_issue_record(
            record_id="I3",
            inspection_key="INS-001",
            issue_category="General Finding",
            issue_tag="Notes",
            issue_severity="Low",
            verification_status="unverified",
            corrective_action_status="none",
            repeat_issue_count_90d=0,
            publication_eligibility="do_not_publish",
            canonical_category=None,
            mapping_status="Needs manual review",
        ),
    ]

    inspection = create_inspection_event(
        inspection_key="INS-001",
        restaurant_id="REST-001",
        restaurant_name="Test Restaurant",
        branch_locality="Downtown",
        city="Test City",
        latitude=17.3850,
        longitude=78.4884,
        fssai_license_no="FSSAI/12345",
        inspection_date=datetime.date(2024, 5, 15),
        official_score_pct=85.5,
        hygiene_status="Poor",
    )

    assessment = assess_restaurant(inspection, issues)
    print(f"Overall Risk Score: {assessment.overall_risk_score}")
    print(f"Risk Level: {assessment.risk_level.value}")
    print(f"Data Coverage: {assessment.data_coverage_percent}%")
    print(f"Total Issues: {assessment.total_issues}")
    print(f"Verified Violations: {assessment.verified_violations}")
    print(f"Unverified Reports: {assessment.unverified_reports}")
    print(f"Category Scores: {assessment.category_scores}")
    print(f"Main Factors: {assessment.main_contributing_factors}")
