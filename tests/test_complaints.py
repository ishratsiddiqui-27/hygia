import json

import pytest
from fastapi.testclient import TestClient

from api import main as api


@pytest.fixture
def complaint_client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "COMPLAINTS_STORE_PATH", tmp_path / "complaints.json")
    return TestClient(api.app)


def test_complaint_lifecycle_and_review_safety(complaint_client):
    created = complaint_client.post("/api/complaints", json={
        "restaurant_id": "AB-HYD-BANJARA-HILLS",
        "complaint_text": "I saw spoiled food stored beside the kitchen entrance.",
        "prediction": {"predicted_category": "Improper storage", "model_confidence": 0.99,
                       "prediction_status": "Predicted", "verification_status": "Verified"},
    })
    assert created.status_code == 201
    record = created.json()
    assert record["complaint_id"]
    assert record["verification_status"] == "Under Review"
    assert record["included_in_risk_score"] is False
    assert record["prediction"]["model_confidence"] == 0.99
    assert complaint_client.get(f"/api/complaints/{record['complaint_id']}").json() == record
    assert complaint_client.get("/api/restaurants/AB-HYD-BANJARA-HILLS/complaints").json() == [record]
    assert complaint_client.get("/api/complaints").json() == [record]


def test_complaint_rejects_invalid_input_and_unknown_restaurant(complaint_client):
    assert complaint_client.post("/api/complaints", json={"restaurant_id": "x", "complaint_text": "short"}).status_code == 422
    assert complaint_client.post("/api/complaints", json={
        "restaurant_id": "not-a-restaurant", "complaint_text": "A sufficiently detailed complaint."
    }).status_code == 404


def test_complaint_store_persists_json(complaint_client, tmp_path):
    response = complaint_client.post("/api/complaints", json={
        "restaurant_id": "AB-HYD-BANJARA-HILLS", "complaint_text": "A sufficiently detailed complaint."
    })
    assert response.status_code == 201
    persisted = json.loads((tmp_path / "complaints.json").read_text(encoding="utf-8"))
    assert persisted[0]["complaint_id"] == response.json()["complaint_id"]

