"""HYGIA NLP Module - Phase 2 Prediction Engine.

Exposes predict_complaint(text: str) for real-time category inference,
confidence estimation, input validation, and uncertainty abstention.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib

DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "complaint_classifier.pkl"

# Centralized Uncertainty Threshold:
# In a 5-class problem, random guess probability is 0.20 (20%).
# Predictions below 0.35 are considered uncertain / low-confidence and abstained.
DEFAULT_UNCERTAINTY_THRESHOLD = 0.35

# Cache loaded model in memory
_CACHED_MODEL_BUNDLE: Optional[Dict[str, Any]] = None


def get_model(model_path: Path = DEFAULT_MODEL_PATH) -> Dict[str, Any]:
    """Load and cache the trained pipeline artifact with validation checks."""
    global _CACHED_MODEL_BUNDLE
    if _CACHED_MODEL_BUNDLE is None:
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model artifact not found at {model_path}. "
                "Ensure src/train.py has been executed to generate models/complaint_classifier.pkl."
            )
        try:
            bundle = joblib.load(model_path)
        except Exception as e:
            raise RuntimeError(f"Failed to deserialize model artifact at {model_path}: {e}") from e

        if not isinstance(bundle, dict) or "pipeline" not in bundle or "classes" not in bundle:
            raise ValueError(f"Corrupt model artifact at {model_path}: missing pipeline or classes bundle.")

        _CACHED_MODEL_BUNDLE = bundle
    return _CACHED_MODEL_BUNDLE


def predict_complaint(
    text: str,
    model_path: Path = DEFAULT_MODEL_PATH,
    uncertainty_threshold: float = DEFAULT_UNCERTAINTY_THRESHOLD,
) -> Dict[str, Any]:
    """Classify a food-safety complaint or inspection finding text.

    Args:
        text: Input string describing observed food-safety issue.
        model_path: Path to serialized model pipeline bundle.
        uncertainty_threshold: Minimum probability required to accept prediction (default: 0.35).

    Returns:
        Dict containing:
            - predicted_category: Optional[str]
            - model_confidence: float (0.0 to 1.0)
            - prediction_status: str ("Predicted", "Uncertain - Abstained", "Rejected: Empty Input")

    CRITICAL SAFETY RULES:
        - Model confidence is strictly linguistic classification certainty, NOT evidence verification.
        - NEVER return "Verified" or treat model output as confirmed violation fact.
    """
    # 1. Input Validation
    if not isinstance(text, str) or not text.strip():
        return {
            "predicted_category": None,
            "model_confidence": 0.0,
            "prediction_status": "Rejected: Empty Input",
        }

    clean_text = text.strip()

    # 2. Model Loading
    bundle = get_model(model_path)
    pipeline = bundle["pipeline"]
    classes = bundle["classes"]

    # 3. Probability Inference
    probs = pipeline.predict_proba([clean_text])[0]
    top_idx = int(probs.argmax())
    top_class = str(classes[top_idx])
    confidence = float(probs[top_idx])

    # 4. Uncertainty Abstention Check
    if confidence < uncertainty_threshold:
        return {
            "predicted_category": None,
            "model_confidence": round(confidence, 4),
            "prediction_status": f"Uncertain - Abstained (Below threshold {uncertainty_threshold:.2f})",
        }

    return {
        "predicted_category": top_class,
        "model_confidence": round(confidence, 4),
        "prediction_status": "Predicted",
    }


if __name__ == "__main__":
    sample_texts = [
        "Cockroaches were seen near food preparation.",
        "Uncovered cooked mutton kept alongside raw chicken inside refrigerator.",
        "Stagnant water near washing sink and dirty broken tiles.",
        "Expired sauce bottles and unlabelled spices past manufacturing date.",
        "Kitchen staff handling food without gloves or medical certificates.",
        "Good food overall, pleasant dining experience.",
        "    ",
    ]
    print("=== HYGIA PREDICTION ENGINE TEST ===")
    for t in sample_texts:
        res = predict_complaint(t)
        print(f"Input: '{t}'")
        print(f"Output: {res}\n")
