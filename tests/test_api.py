"""
Tests for HYGIA FastAPI endpoints.
"""

from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_restaurants():
    response = client.get("/api/restaurants")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 33  # 33 unique restaurant branches in workbook
    first = data[0]
    assert "restaurant_id" in first
    assert "restaurant_name" in first
    assert "latest_risk_score" in first
    assert "latest_risk_level" in first


def test_get_restaurant_detail():
    # Pick a known restaurant ID from the dataset
    response = client.get("/api/restaurants/AB-HYD-BANJARA-HILLS")
    assert response.status_code == 200
    data = response.json()
    assert "restaurant" in data
    assert "inspections" in data
    assert data["restaurant"]["restaurant_id"] == "AB-HYD-BANJARA-HILLS"


def test_get_restaurant_detail_not_found():
    response = client.get("/api/restaurants/NONEXISTENT-REST")
    assert response.status_code == 404


def test_get_restaurant_risk():
    response = client.get("/api/restaurants/AB-HYD-BANJARA-HILLS/risk")
    assert response.status_code == 200
    data = response.json()
    assert "overall_risk_score" in data
    assert "risk_level" in data
    assert "category_scores" in data
    assert 0.0 <= data["overall_risk_score"] <= 100.0
    assert data["risk_level"] in ["Low", "Moderate", "High", "Critical"]


def test_get_analytics_overview():
    response = client.get("/api/analytics/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["total_restaurants"] == 33
    assert data["total_inspections"] == 39
    assert data["total_issues"] == 97
    assert "risk_distribution" in data
    assert "top_risk_categories" in data
