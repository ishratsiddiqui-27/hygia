"""Unit tests for HYGIA FastAPI complaint classification endpoints."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.complaints import ComplaintRequest, ComplaintResponse, classify_complaint_endpoint
from api.main import health_check, root


class TestComplaintAPI(unittest.TestCase):
    """Test suite for FastAPI endpoints and Pydantic schema validation."""

    def test_health_and_root_endpoints(self):
        """Verify root banner and health check endpoints."""
        root_data = root()
        self.assertEqual(root_data["status"], "online")
        self.assertEqual(root_data["service"], "HYGIA Food-Safety NLP Service")

        health_data = health_check()
        self.assertEqual(health_data["status"], "healthy")
        self.assertEqual(len(health_data["supported_categories"]), 5)

    def test_classify_valid_complaint(self):
        """Verify POST /ml/classify logic on valid complaint payload."""
        req = ComplaintRequest(complaint_text="Cockroaches were seen near food preparation.")
        resp: ComplaintResponse = classify_complaint_endpoint(req)

        self.assertTrue(resp.success)
        self.assertEqual(resp.predicted_category, "Pest infestation")
        self.assertGreater(resp.model_confidence, 0.35)
        self.assertEqual(resp.prediction_status, "Predicted")
        # Strict rule: verification_status must remain 'Under Review'
        self.assertEqual(resp.verification_status, "Under Review")

    def test_classify_empty_complaint(self):
        """Verify handling of empty complaint text in endpoint."""
        req = ComplaintRequest(complaint_text="   ")
        resp: ComplaintResponse = classify_complaint_endpoint(req)

        self.assertFalse(resp.success)
        self.assertIsNone(resp.predicted_category)
        self.assertEqual(resp.model_confidence, 0.0)
        self.assertEqual(resp.prediction_status, "Rejected: Empty Input")
        self.assertEqual(resp.verification_status, "Under Review")

    def test_pydantic_schema_validation(self):
        """Verify Pydantic enforces required string fields."""
        # Valid instantiation
        valid_obj = ComplaintRequest(complaint_text="Dirty kitchen floors")
        self.assertEqual(valid_obj.complaint_text, "Dirty kitchen floors")

        # Serialized dict structure
        dict_repr = valid_obj.model_dump()
        self.assertIn("complaint_text", dict_repr)


if __name__ == "__main__":
    unittest.main()
