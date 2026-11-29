"""Unit tests for HYGIA prediction engine."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.predict import get_model, predict_complaint


class TestPredictionEngine(unittest.TestCase):
    """Test suite for model loading, prediction, abstention, and edge cases."""

    def test_model_loading(self):
        """Verify model bundle loads and contains required pipeline and metadata."""
        bundle = get_model()
        self.assertIsInstance(bundle, dict)
        self.assertIn("pipeline", bundle)
        self.assertIn("classes", bundle)
        self.assertEqual(len(bundle["classes"]), 5)
        self.assertEqual(bundle.get("uncertainty_threshold"), 0.35)

    def test_valid_pest_prediction(self):
        """Verify prediction on explicit pest infestation complaint."""
        text = "Cockroaches were seen near food preparation."
        res = predict_complaint(text)
        self.assertEqual(res["predicted_category"], "Pest infestation")
        self.assertGreater(res["model_confidence"], 0.35)
        self.assertEqual(res["prediction_status"], "Predicted")

    def test_valid_storage_prediction(self):
        """Verify prediction on cold storage violation."""
        text = "Uncovered cooked chicken stored inside domestic refrigerator without temperature monitoring."
        res = predict_complaint(text)
        self.assertEqual(res["predicted_category"], "Improper storage")
        self.assertGreater(res["model_confidence"], 0.40)
        self.assertEqual(res["prediction_status"], "Predicted")

    def test_valid_hygiene_prediction(self):
        """Verify prediction on kitchen drain/flooring sanitation issue."""
        text = "Water stagnation near dishwashing sink and clogged dirty drains."
        res = predict_complaint(text)
        self.assertEqual(res["predicted_category"], "Kitchen hygiene")
        self.assertGreater(res["model_confidence"], 0.40)
        self.assertEqual(res["prediction_status"], "Predicted")

    def test_empty_and_whitespace_input(self):
        """Verify graceful rejection of empty or blank inputs."""
        empty_samples = ["", "   ", "\n\t", None]
        for sample in empty_samples:
            res = predict_complaint(sample)
            self.assertIsNone(res["predicted_category"])
            self.assertEqual(res["model_confidence"], 0.0)
            self.assertEqual(res["prediction_status"], "Rejected: Empty Input")

    def test_uncertain_abstention(self):
        """Verify abstention behavior when prediction confidence is below strict threshold."""
        # Using a high threshold (e.g. 0.99) should trigger abstention
        res = predict_complaint("Some general food issue", uncertainty_threshold=0.99)
        self.assertIsNone(res["predicted_category"])
        self.assertIn("Uncertain - Abstained", res["prediction_status"])

    def test_non_verification_safety_rule(self):
        """Ensure model output never returns 'Verified' or claims factual truth."""
        res = predict_complaint("Cockroaches were seen near food preparation.")
        self.assertNotIn("Verified", str(res.values()))


if __name__ == "__main__":
    unittest.main()
