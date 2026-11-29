from datetime import date, timedelta

from fastapi.testclient import TestClient

from api import main as api
from engine.categories import CONSUMER_CATEGORIES
from engine.risk_engine import (
    RiskLevel,
    calculate_corrective_action_reduction,
    calculate_recency_penalty,
    compute_hygia_risk_score,
    create_issue_record,
    has_corrective_action,
)
from engine.categories import get_canonical_category


TODAY = date(2026, 11, 29)


def issue(record_id, category, severity="High", status="verified", **kwargs):
    return create_issue_record(
        record_id=record_id,
        inspection_key="AUDIT-1",
        issue_category=category,
        issue_tag=category,
        issue_severity=severity,
        verification_status=status,
        canonical_category=category,
        mapping_status="Mapped",
        **kwargs,
    )


def test_high_severity_verified_incident_and_two_category_aggregation():
    findings = [
        issue("A", "Expired food", "High"),
        issue("B", "Improper storage", "Medium"),
    ]
    score, level, categories, meta = compute_hygia_risk_score(findings, TODAY, today=TODAY)
    assert score == 70  # 25 baseline + 30 + 15 verified points
    assert level == RiskLevel.HIGH
    assert categories[CONSUMER_CATEGORIES["Expired food"]] == 30
    assert categories[CONSUMER_CATEGORIES["Improper storage"]] == 15
    assert meta["score_components"]["uncapped_total"] == 70


def test_category_without_incidents_is_unavailable_not_zero():
    _, _, categories, meta = compute_hygia_risk_score(
        [issue("A", "Pest infestation")], TODAY, today=TODAY
    )
    label = CONSUMER_CATEGORIES["Water contamination"]
    assert categories[label] is None
    assert meta["category_evidence"][label] == "no_records"


def test_fifteen_day_old_inspection_has_no_recency_penalty():
    inspection_date = TODAY - timedelta(days=15)
    assert calculate_recency_penalty(inspection_date, TODAY) == 0
    _, _, _, meta = compute_hygia_risk_score(
        [issue("A", "Pest infestation")], inspection_date, today=TODAY
    )
    assert meta["inspection_age_days"] == 15
    assert not any("15 days ago" in factor for factor in meta["main_contributing_factors"])


def test_missing_issue_history_has_insufficient_evidence():
    score, _, categories, meta = compute_hygia_risk_score([], TODAY - timedelta(days=900), today=TODAY)
    assert score == 25
    assert categories == {}
    assert meta["assessment_status"] == "insufficient_evidence"
    assert meta["data_coverage_percent"] == 0


def test_unverified_and_disputed_records_do_not_add_risk_or_repeat_bonus():
    findings = [
        issue("A", "Pest infestation", "Critical", "unverified", repeat_issue_count_90d=4),
        issue("B", "Expired food", "High", "disputed", repeat_issue_count_90d=3),
    ]
    score, _, categories, meta = compute_hygia_risk_score(findings, TODAY, today=TODAY)
    assert score == 25
    assert meta["verified_violations"] == 0
    assert meta["unverified_reports"] == 2
    assert meta["assessment_status"] == "insufficient_evidence"
    assert categories[CONSUMER_CATEGORIES["Pest infestation"]] is None


def test_category_contributions_reconcile_with_overall_formula_and_cap():
    findings = [
        issue(f"I{i}", "Pest infestation", "Critical", repeat_issue_count_90d=4)
        for i in range(4)
    ]
    score, _, categories, meta = compute_hygia_risk_score(findings, TODAY, today=TODAY)
    component_sum = 25 + sum(value or 0 for value in categories.values()) + meta["score_components"]["recency_adjustment"]
    assert component_sum == meta["score_components"]["uncapped_total"]
    assert score == 100
    assert meta["repeat_bonus"] == 20


def test_action_pending_verification_is_not_a_verified_reduction():
    assert not has_corrective_action("Notice Issued / Action Pending Verification")
    assert has_corrective_action("completed")
    assert calculate_corrective_action_reduction("completed", TODAY - timedelta(days=1), TODAY) == 0


def test_actual_staff_hygiene_source_category_maps_to_canonical():
    assert get_canonical_category("Compliance & Staff Hygiene Documentation", "Mapped") == "Staff hygiene"


def test_disputed_and_missing_issue_verification_inherit_inspection_status():
    mapped = api._dict_to_issue_record(
        {"record_id": "R1", "inspection_key": "I1", "issue_category": "Expired food", "issue_tag": "food", "issue_severity": "Critical"},
        [],
        default_verification_status="Unverified",
        default_publication_eligibility="Do not publish as verified",
    )
    assert mapped.verification_status == "Unverified"
    assert mapped.publication_eligibility == "Do not publish as verified"


def test_paradise_secunderabad_api_respects_event_verification():
    client = TestClient(api.app)
    response = client.get("/api/restaurants/PB-HYD-SECUNDERABAD/risk")
    assert response.status_code == 200
    payload = response.json()
    assert payload["assessment_status"] == "insufficient_evidence"
    assert payload["verified_violations"] == 0
    assert payload["unverified_reports"] == 4
    assert payload["data_coverage_percent"] == 50.0
    assert payload["mapped_issue_coverage_percent"] == 100.0
    assert all(value is None for value in payload["category_scores"].values())


def test_missing_restaurant_inspection_history_is_not_a_zero_risk_result():
    client = TestClient(api.app)
    response = client.get("/api/restaurants/NONEXISTENT-REST/risk")
    assert response.status_code == 404

