"""
HYGIA Backend API (Supabase & Excel Fallback Architecture)

Integrates the deterministic HYGIA risk engine with Supabase database (using actual
tables inspections and inspection_issues linked via inspection_key and restaurant_id
as the stable branch identifier). Falls back cleanly to local Excel data if Supabase
credentials are not configured, with explicit operational status reporting.
"""

from __future__ import annotations

import datetime
import json
import os
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
from pydantic import BaseModel, Field
from supabase import create_client, Client

from engine.risk_engine import (
    IssueRecord,
    InspectionEvent,
    RiskAssessment,
    RiskLevel,
    assess_restaurant,
    compute_hygia_risk_score,
)
from engine.categories import CANONICAL_CATEGORIES, CONSUMER_CATEGORIES

app = FastAPI(
    title="HYGIA Food-Safety Risk Assessment API",
    description="Deterministic, rule-based food safety risk scores integrated with Supabase and Excel fallback.",
    version="1.1.0",
)

# CORS: origins are configurable for the browser extension and local development.
_cors_origins = [origin.strip() for origin in os.environ.get(
    "HYGIA_CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000",
).split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Supabase Configuration ────────────────────────────────────────────────────
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")

_supabase_client: Optional[Client] = None

def get_supabase_client() -> Optional[Client]:
    """Initialize and return Supabase client if environment variables are present."""
    global _supabase_client
    if _supabase_client is not None:
        return _supabase_client

    if SUPABASE_URL and SUPABASE_ANON_KEY:
        try:
            _supabase_client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
            return _supabase_client
        except Exception as e:
            print(f"Warning: Failed to initialize Supabase client: {e}")
    return None


# ── Excel Data Fallback & Local Cache ────────────────────────────────────────
EXCEL_PATH = Path("data/HYGIA_Person1_Final.xlsx")
_excel_cache: Dict[str, pd.DataFrame] = {}

def load_excel_data():
    """Load Excel sheets into memory as fallback."""
    if not _excel_cache and EXCEL_PATH.exists():
        xls = pd.ExcelFile(EXCEL_PATH)
        for sheet in ["inspections", "inspection_issues", "inspection_issues_categorized", "restaurant_branches"]:
            if sheet in xls.sheet_names:
                _excel_cache[sheet] = pd.read_excel(xls, sheet_name=sheet)

load_excel_data()


# ── Pydantic Response Schemas ───────────────────────────────────────────────

class RiskResponse(BaseModel):
    inspection_key: str
    restaurant_id: str
    restaurant_name: str
    overall_risk_score: float
    risk_level: str
    category_scores: Dict[str, Optional[float]]
    data_coverage_percent: float
    assessment_status: str
    coverage_basis: str
    mapped_issue_coverage_percent: float
    category_evidence: Dict[str, str]
    inspection_age_days: Optional[int]
    score_components: Dict[str, float]
    main_contributing_factors: List[str]
    assessment_timestamp: str
    total_issues: int
    mapped_issues: int
    unmapped_issues: int
    verified_violations: int
    unverified_reports: int
    data_source: str  # "supabase" or "excel_fallback"


class RestaurantSummary(BaseModel):
    restaurant_id: str
    restaurant_name: str
    branch_locality: str
    city: str
    latitude: Optional[float]
    longitude: Optional[float]
    latest_inspection_date: Optional[str]
    latest_risk_score: Optional[float]
    latest_risk_level: Optional[str]
    total_inspections: int


class AnalyticsOverview(BaseModel):
    total_restaurants: int
    total_inspections: int
    total_issues: int
    risk_distribution: Dict[str, int]
    top_risk_categories: Dict[str, int]
    coverage_summary: Dict[str, Any]
    backend_mode: str
    supabase_configured: bool


class ComplaintPrediction(BaseModel):
    predicted_category: Optional[str] = Field(default=None, max_length=120)
    model_confidence: Optional[float] = Field(default=None, ge=0, le=1)
    prediction_status: Optional[str] = Field(default=None, max_length=100)


class ComplaintCreate(BaseModel):
    restaurant_id: str = Field(min_length=1, max_length=200)
    complaint_text: str = Field(min_length=10, max_length=5000)
    prediction: Optional[ComplaintPrediction] = None


COMPLAINTS_STORE_PATH = Path(os.environ.get("HYGIA_COMPLAINTS_STORE", "data/complaints_store.json"))
_complaints_lock = threading.Lock()


def _read_complaints() -> List[Dict[str, Any]]:
    if not COMPLAINTS_STORE_PATH.exists():
        return []
    try:
        value = json.loads(COMPLAINTS_STORE_PATH.read_text(encoding="utf-8"))
        return value if isinstance(value, list) else []
    except (OSError, json.JSONDecodeError):
        raise HTTPException(status_code=500, detail="Complaint store is unavailable or invalid")


def _write_complaints(records: List[Dict[str, Any]]) -> None:
    COMPLAINTS_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = COMPLAINTS_STORE_PATH.with_suffix(COMPLAINTS_STORE_PATH.suffix + ".tmp")
    temporary.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(COMPLAINTS_STORE_PATH)


# ── Data Access Layer (Supabase with Excel Fallback) ──────────────────────────

def fetch_inspections_db() -> tuple[List[Dict[str, Any]], str]:
    """Fetch inspections from Supabase table 'inspections' or fallback to Excel."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("inspections").select("*").execute()
            if res.data:
                return res.data, "supabase"
        except Exception as e:
            print(f"Supabase inspections fetch error (falling back to Excel): {e}")

    # Fallback to Excel
    df = _excel_cache.get("inspections")
    if df is not None:
        records = df.to_dict(orient="records")
        return records, "excel_fallback"

    return [], "unavailable"


def fetch_issues_db() -> tuple[List[Dict[str, Any]], str]:
    """Fetch issues from Supabase table 'inspection_issues' or fallback to Excel."""
    client = get_supabase_client()
    if client:
        try:
            res = client.table("inspection_issues").select("*").execute()
            if res.data:
                return res.data, "supabase"
        except Exception as e:
            print(f"Supabase inspection_issues fetch error (falling back to Excel): {e}")

    # Fallback to Excel
    df = _excel_cache.get("inspection_issues")
    if df is not None:
        records = df.to_dict(orient="records")
        return records, "excel_fallback"

    return [], "unavailable"


def fetch_branches_db() -> tuple[List[Dict[str, Any]], str]:
    """Fetch branches/restaurants or extract unique branches from inspections."""
    df = _excel_cache.get("restaurant_branches")
    if df is not None:
        return df.to_dict(orient="records"), "excel_fallback"

    # Extract from inspections if branches sheet missing
    inspections, source = fetch_inspections_db()
    seen = set()
    branches = []
    for insp in inspections:
        rid = insp.get("restaurant_id")
        if rid and rid not in seen:
            seen.add(rid)
            branches.load({
                "restaurant_id": rid,
                "restaurant_name": insp.get("restaurant_name"),
                "branch_locality": insp.get("branch_locality"),
                "city": insp.get("city"),
                "latitude": insp.get("latitude"),
                "longitude": insp.get("longitude"),
            }) if hasattr(branches, 'load') else branches.append({
                "restaurant_id": rid,
                "restaurant_name": insp.get("restaurant_name"),
                "branch_locality": insp.get("branch_locality"),
                "city": insp.get("city"),
                "latitude": insp.get("latitude"),
                "longitude": insp.get("longitude"),
            })
    return branches, source


def fetch_categorized_issues_db() -> List[Dict[str, Any]]:
    """Fetch categorized issues from Excel sheet (or map from DB)."""
    df = _excel_cache.get("inspection_issues_categorized")
    if df is not None:
        return df.to_dict(orient="records")
    return []


# ── Conversion Helpers ────────────────────────────────────────────────────────

def _dict_to_inspection_event(row: Dict[str, Any]) -> InspectionEvent:
    insp_date = row.get("inspection_date")
    if not insp_date or pd.isna(insp_date):
        d = datetime.date(2024, 1, 1)
    elif isinstance(insp_date, str):
        try:
            d = datetime.date.fromisoformat(insp_date.split("T")[0])
        except Exception:
            d = datetime.date(2024, 1, 1)
    elif isinstance(insp_date, (datetime.datetime, datetime.date)):
        d = insp_date.date() if isinstance(insp_date, datetime.datetime) else insp_date
    else:
        d = datetime.date(2024, 1, 1)

    corr_date = row.get("corrective_action_date")
    c_date = None
    if corr_date and pd.notna(corr_date):
        if isinstance(corr_date, str):
            try:
                c_date = datetime.date.fromisoformat(corr_date.split("T")[0])
            except Exception:
                pass
        elif isinstance(corr_date, (datetime.datetime, datetime.date)):
            c_date = corr_date.date() if isinstance(corr_date, datetime.datetime) else corr_date

    return InspectionEvent(
        inspection_key=str(row.get("inspection_key", "")),
        restaurant_id=str(row.get("restaurant_id", "")),
        restaurant_name=str(row.get("restaurant_name", "")),
        branch_locality=str(row.get("branch_locality", "")),
        city=str(row.get("city", "")),
        latitude=float(row.get("latitude", 0.0)) if pd.notna(row.get("latitude")) and row.get("latitude") is not None else 0.0,
        longitude=float(row.get("longitude", 0.0)) if pd.notna(row.get("longitude")) and row.get("longitude") is not None else 0.0,
        fssai_license_no=str(row.get("fssai_license_no")) if pd.notna(row.get("fssai_license_no")) and row.get("fssai_license_no") is not None else None,
        inspection_date=d,
        inspection_type=str(row.get("inspection_type", "Routine")),
        official_score_pct=float(row.get("official_score_pct", 0.0)) if pd.notna(row.get("official_score_pct")) and row.get("official_score_pct") is not None else 0.0,
        hygiene_status=str(row.get("hygiene_status", "Unknown")),
        verification_status=(
            str(row.get("verification_status"))
            if pd.notna(row.get("verification_status")) and row.get("verification_status")
            else "unverified"
        ),
        verified_by=str(row.get("verified_by")) if pd.notna(row.get("verified_by")) and row.get("verified_by") is not None else None,
        evidence_url=str(row.get("evidence_url")) if pd.notna(row.get("evidence_url")) and row.get("evidence_url") is not None else None,
        corrective_action_status=str(row.get("corrective_action_status", "none")),
        corrective_action_date=c_date,
        repeat_issue_count_90d=int(row.get("repeat_issue_count_90d", 0)) if pd.notna(row.get("repeat_issue_count_90d")) and row.get("repeat_issue_count_90d") is not None else 0,
        branch_match_confidence=float(row.get("branch_match_confidence", 1.0)) if pd.notna(row.get("branch_match_confidence")) and row.get("branch_match_confidence") is not None else 1.0,
        data_is_synthetic=bool(row.get("data_is_synthetic", False)),
        event_level_conflict_review=str(row.get("event_level_conflict_review")) if pd.notna(row.get("event_level_conflict_review")) and row.get("event_level_conflict_review") is not None else None,
        publication_eligibility=str(row.get("publication_eligibility", "eligible")),
    )


def _dict_to_issue_record(
    row: Dict[str, Any],
    categorized_records: List[Dict[str, Any]],
    default_verification_status: str = "unverified",
    default_publication_eligibility: str = "eligible",
) -> IssueRecord:
    rec_id = str(row.get("record_id", ""))
    canonical_cat = None
    map_status = None

    for cat_row in categorized_records:
        if str(cat_row.get("record_id", "")) == rec_id:
            c = cat_row.get("canonical_category")
            if pd.notna(c) and c is not None:
                canonical_cat = str(c)
            m = cat_row.get("mapping_status")
            if pd.notna(m) and m is not None:
                map_status = str(m)
            break

    issue_verification = (
        str(row.get("verification_status"))
        if pd.notna(row.get("verification_status")) and row.get("verification_status")
        else default_verification_status
    )
    # A parent inspection that is not verified cannot confer verified status to
    # its linked issue rows, even if an issue row contains a conflicting value.
    if default_verification_status.strip().lower() not in {"verified", "confirmed"}:
        issue_verification = default_verification_status

    return IssueRecord(
        record_id=rec_id,
        inspection_key=str(row.get("inspection_key", "")),
        issue_category=str(row.get("issue_category", "")),
        issue_tag=str(row.get("issue_tag", "")),
        issue_severity=str(row.get("issue_severity", "Medium")),
        verification_status=issue_verification,
        corrective_action_status=str(row.get("corrective_action_status")) if pd.notna(row.get("corrective_action_status")) and row.get("corrective_action_status") is not None else None,
        corrective_action_date=None,
        repeat_issue_count_90d=int(row.get("repeat_issue_count_90d", 0)) if pd.notna(row.get("repeat_issue_count_90d")) and row.get("repeat_issue_count_90d") is not None else 0,
        publication_eligibility=(
            str(row.get("publication_eligibility"))
            if pd.notna(row.get("publication_eligibility")) and row.get("publication_eligibility")
            else default_publication_eligibility
        ),
        canonical_category=canonical_cat,
        mapping_status=map_status,
    )


# ── API Endpoints ─────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    supabase_active = get_supabase_client() is not None
    return {
        "status": "ok",
        "timestamp": datetime.datetime.now().isoformat(),
        "supabase_configured": supabase_active,
        "supabase_url": SUPABASE_URL if SUPABASE_URL else None,
    }


@app.get("/api/restaurants", response_model=List[RestaurantSummary])
def get_restaurants():
    """
    GET /api/restaurants
    Return available restaurants with identification and locality fields.
    Stable restaurant identifier: restaurant_id (branch level).
    """
    branches, source = fetch_branches_db()
    inspections, _ = fetch_inspections_db()
    issues, _ = fetch_issues_db()
    cat_issues = fetch_categorized_issues_db()

    # Index inspections by restaurant_id
    insp_by_rest: Dict[str, List[Dict[str, Any]]] = {}
    for insp in inspections:
        rid = insp.get("restaurant_id")
        if rid:
            if rid not in insp_by_rest:
                insp_by_rest[rid] = []
            insp_by_rest[rid].append(insp)

    results = []
    for branch in branches:
        rest_id = branch.get("restaurant_id")
        if not rest_id:
            continue

        rest_insps = insp_by_rest.get(rest_id, [])
        total_insp = len(rest_insps)

        latest_score = None
        latest_level = None
        latest_date = None

        if rest_insps:
            # Sort by inspection_date descending
            sorted_insps = sorted(rest_insps, key=lambda x: str(x.get("inspection_date", "")), reverse=True)
            latest_insp = sorted_insps[0]
            latest_date = str(latest_insp.get("inspection_date", ""))

            event = _dict_to_inspection_event(latest_insp)
            matching_issues = [
                _dict_to_issue_record(i, cat_issues, event.verification_status, event.publication_eligibility)
                for i in issues
                if str(i.get("inspection_key", "")) == event.inspection_key
            ]

            assessment = assess_restaurant(event, matching_issues)
            latest_score = assessment.overall_risk_score
            latest_level = assessment.risk_level.value

        results.append(
            RestaurantSummary(
                restaurant_id=str(rest_id),
                restaurant_name=str(branch.get("restaurant_name", "")),
                branch_locality=str(branch.get("branch_locality", "")),
                city=str(branch.get("city", "")),
                latitude=float(branch["latitude"]) if pd.notna(branch.get("latitude")) and branch.get("latitude") is not None else None,
                longitude=float(branch["longitude"]) if pd.notna(branch.get("longitude")) and branch.get("longitude") is not None else None,
                latest_inspection_date=latest_date,
                latest_risk_score=latest_score,
                latest_risk_level=latest_level,
                total_inspections=total_insp,
            )
        )

    return results


@app.get("/api/restaurants/{restaurant_id}")
def get_restaurant_detail(restaurant_id: str):
    """
    GET /api/restaurants/{restaurant_id}
    Return restaurant details and available inspection history.
    """
    branches, _ = fetch_branches_db()
    inspections, _ = fetch_inspections_db()

    branch_match = [b for b in branches if str(b.get("restaurant_id")) == restaurant_id]
    if not branch_match:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    branch = branch_match[0]
    clean_branch = {k: (None if pd.isna(v) else v) for k, v in branch.items()}

    rest_insps = [i for i in inspections if str(i.get("restaurant_id")) == restaurant_id]
    clean_insps = [{k: (None if pd.isna(v) else v) for k, v in insp.items()} for insp in rest_insps]

    return {
        "restaurant": clean_branch,
        "inspections": clean_insps,
    }


@app.get("/api/restaurants/{restaurant_id}/risk", response_model=RiskResponse)
def get_restaurant_risk(restaurant_id: str):
    """
    GET /api/restaurants/{restaurant_id}/risk
    Return overall risk score, category-wise risk scores, risk level, data coverage,
    contributing factors, and assessment timestamp.
    """
    inspections, source = fetch_inspections_db()
    issues, _ = fetch_issues_db()
    cat_issues = fetch_categorized_issues_db()

    rest_insps = [i for i in inspections if str(i.get("restaurant_id")) == restaurant_id]
    if not rest_insps:
        raise HTTPException(status_code=404, detail="No inspections found for restaurant")

    # Latest inspection
    sorted_insps = sorted(rest_insps, key=lambda x: str(x.get("inspection_date", "")), reverse=True)
    latest_insp = sorted_insps[0]
    event = _dict_to_inspection_event(latest_insp)

    matching_issues = [
        _dict_to_issue_record(i, cat_issues, event.verification_status, event.publication_eligibility)
        for i in issues
        if str(i.get("inspection_key", "")) == event.inspection_key
    ]

    assessment = assess_restaurant(event, matching_issues)

    return RiskResponse(
        inspection_key=assessment.inspection_key,
        restaurant_id=assessment.restaurant_id,
        restaurant_name=assessment.restaurant_name,
        overall_risk_score=assessment.overall_risk_score,
        risk_level=assessment.risk_level.value,
        category_scores=assessment.category_scores,
        data_coverage_percent=assessment.data_coverage_percent,
        assessment_status=assessment.assessment_status,
        coverage_basis=assessment.coverage_basis,
        mapped_issue_coverage_percent=assessment.mapped_issue_coverage_percent,
        category_evidence=assessment.category_evidence,
        inspection_age_days=assessment.inspection_age_days,
        score_components=assessment.score_components,
        main_contributing_factors=assessment.main_contributing_factors,
        assessment_timestamp=assessment.assessment_timestamp.isoformat(),
        total_issues=assessment.total_issues,
        mapped_issues=assessment.mapped_issues,
        unmapped_issues=assessment.unmapped_issues,
        verified_violations=assessment.verified_violations,
        unverified_reports=assessment.unverified_reports,
        data_source=source,
    )


@app.get("/api/analytics/overview", response_model=AnalyticsOverview)
def get_analytics_overview():
    """
    GET /api/analytics/overview
    Return total restaurants, risk-level distribution, category-wise risk summaries,
    and inspection and issue statistics.
    """
    branches, _ = fetch_branches_db()
    inspections, source = fetch_inspections_db()
    issues, _ = fetch_issues_db()
    cat_issues = fetch_categorized_issues_db()

    total_restaurants = len(branches)
    total_inspections = len(inspections)
    total_issues = len(issues)

    risk_dist = {"Low": 0, "Moderate": 0, "High": 0, "Critical": 0}
    cat_counts = {cat_name: 0 for cat_name in CONSUMER_CATEGORIES.values()}

    # Calculate latest risk for all branches
    insp_by_rest: Dict[str, List[Dict[str, Any]]] = {}
    for insp in inspections:
        rid = insp.get("restaurant_id")
        if rid:
            if rid not in insp_by_rest:
                insp_by_rest[rid] = []
            insp_by_rest[rid].append(insp)

    for branch in branches:
        rest_id = branch.get("restaurant_id")
        rest_insps = insp_by_rest.get(rest_id, [])
        if rest_insps:
            sorted_insps = sorted(rest_insps, key=lambda x: str(x.get("inspection_date", "")), reverse=True)
            latest_insp = sorted_insps[0]
            event = _dict_to_inspection_event(latest_insp)
            matching_issues = [
                _dict_to_issue_record(i, cat_issues, event.verification_status, event.publication_eligibility)
                for i in issues
                if str(i.get("inspection_key", "")) == event.inspection_key
            ]
            assessment = assess_restaurant(event, matching_issues)
            risk_dist[assessment.risk_level.value] += 1

    # Consumer category issue counts
    for cat_row in cat_issues:
        c = cat_row.get("canonical_category")
        status = cat_row.get("mapping_status")
        if status == "Mapped" and c in CONSUMER_CATEGORIES:
            consumer_name = CONSUMER_CATEGORIES[c]
            cat_counts[consumer_name] = cat_counts.get(consumer_name, 0) + 1

    mapped_count = sum(1 for i in cat_issues if i.get("mapping_status") == "Mapped" and i.get("canonical_category") is not None)
    coverage_pct = round((mapped_count / total_issues * 100), 1) if total_issues > 0 else 0.0

    supabase_active = get_supabase_client() is not None

    return AnalyticsOverview(
        total_restaurants=total_restaurants,
        total_inspections=total_inspections,
        total_issues=total_issues,
        risk_distribution=risk_dist,
        top_risk_categories=cat_counts,
        coverage_summary={
            "mapped_issues": mapped_count,
            "total_issues": total_issues,
            "coverage_percent": coverage_pct,
        },
        backend_mode=source,
        supabase_configured=supabase_active,
    )


@app.post("/api/complaints", status_code=201)
def create_complaint(payload: ComplaintCreate):
    """Store a citizen report separately; reports never enter confirmed risk data."""
    complaint_text = payload.complaint_text.strip()
    if len(complaint_text) < 10:
        raise HTTPException(status_code=422, detail="complaint_text must contain at least 10 non-whitespace characters")
    branches, _ = fetch_branches_db()
    if not any(str(branch.get("restaurant_id")) == payload.restaurant_id for branch in branches):
        raise HTTPException(status_code=404, detail="Restaurant not found")
    record = {
        "complaint_id": str(uuid.uuid4()),
        "restaurant_id": payload.restaurant_id,
        "complaint_text": complaint_text,
        "prediction": payload.prediction.dict() if payload.prediction else None,
        "verification_status": "Under Review",
        "included_in_risk_score": False,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    with _complaints_lock:
        records = _read_complaints()
        records.append(record)
        _write_complaints(records)
    return record


@app.get("/api/complaints")
def list_complaints(restaurant_id: Optional[str] = Query(default=None)):
    with _complaints_lock:
        records = _read_complaints()
    if restaurant_id:
        records = [record for record in records if record["restaurant_id"] == restaurant_id]
    return records


@app.get("/api/complaints/{complaint_id}")
def get_complaint(complaint_id: str):
    with _complaints_lock:
        records = _read_complaints()
    for record in records:
        if record["complaint_id"] == complaint_id:
            return record
    raise HTTPException(status_code=404, detail="Complaint not found")


@app.get("/api/restaurants/{restaurant_id}/complaints")
def get_restaurant_complaints(restaurant_id: str):
    with _complaints_lock:
        records = _read_complaints()
    return [record for record in records if record["restaurant_id"] == restaurant_id]
