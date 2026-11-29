import pytest
from fastapi.testclient import TestClient
import os
from api.main import app

client = TestClient(app)

def test_database_connection_failure_simulation():
    # Simulate failed connection by providing invalid credentials
    original_url = os.environ.get("SUPABASE_URL")
    os.environ["SUPABASE_URL"] = "https://invalid-url.supabase.co"
    try:
        response = client.get("/health")
        assert response.status_code == 200
        # API should still work (fall back to Excel)
    finally:
        if original_url:
            os.environ["SUPABASE_URL"] = original_url
        else:
            del os.environ["SUPABASE_URL"]

def test_json_validity():
    response = client.get("/api/restaurants")
    assert response.headers["Content-Type"] == "application/json"

def test_score_range_consistency():
    # Check consistency between category scores and overall score
    response = client.get("/api/restaurants/AB-HYD-BANJARA-HILLS/risk")
    assert response.status_code == 200
    data = response.json()
    assert 0.0 <= data["overall_risk_score"] <= 100.0
    for cat, score in data["category_scores"].items():
        if score is not None:
            assert 0.0 <= score <= 100.0
        else:
            assert data["category_evidence"].get(cat) in {"under_review", "no_records"}
