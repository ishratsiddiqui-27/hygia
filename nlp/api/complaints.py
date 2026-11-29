"""HYGIA NLP Module - FastAPI Complaint Classification Router.

Implements POST /ml/classify with Pydantic request and response models.
Strictly ensures verification_status is preserved as 'Under Review'.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.predict import predict_complaint

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


class ComplaintRequest(BaseModel):
    """Input payload for food-safety complaint text classification."""

    complaint_text: str = Field(
        ...,
        description="Text describing the food-safety issue, hygiene violation, or citizen complaint.",
        examples=["Cockroaches were seen near food preparation."],
    )


class ComplaintResponse(BaseModel):
    """Response payload for food-safety complaint classification."""

    success: bool = Field(
        ...,
        description="True if inference executed successfully.",
    )
    predicted_category: Optional[str] = Field(
        None,
        description="Assigned canonical category name, or null if abstained/empty.",
    )
    model_confidence: float = Field(
        ...,
        description="Model output confidence probability (0.0 to 1.0).",
    )
    prediction_status: str = Field(
        ...,
        description="Status of prediction: 'Predicted', 'Uncertain - Abstained', or rejection notice.",
    )
    verification_status: str = Field(
        default="Under Review",
        description="Factual evidence verification status. Always 'Under Review' until confirmed by human inspector.",
    )


@router.post(
    "/classify",
    response_model=ComplaintResponse,
    summary="Classify food safety complaint finding",
    status_code=status.HTTP_200_OK,
)
def classify_complaint_endpoint(payload: ComplaintRequest) -> ComplaintResponse:
    """Classify a citizen complaint or inspection observation into a canonical category.

    CRITICAL SAFETY RULES:
    - Model confidence measures linguistic similarity, NOT factual veracity.
    - verification_status remains 'Under Review' and is never modified by NLP.
    """
    raw_text = payload.complaint_text

    # Validate empty or whitespace-only inputs
    if not raw_text or not raw_text.strip():
        return ComplaintResponse(
            success=False,
            predicted_category=None,
            model_confidence=0.0,
            prediction_status="Rejected: Empty Input",
            verification_status="Under Review",
        )

    try:
        prediction_result = predict_complaint(raw_text)
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Model artifact unavailable: {e}",
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failure: {e}",
        ) from e

    pred_cat = prediction_result.get("predicted_category")
    confidence = prediction_result.get("model_confidence", 0.0)
    pred_status = prediction_result.get("prediction_status", "Predicted")

    # If abstained due to uncertainty
    is_success = pred_cat is not None

    return ComplaintResponse(
        success=is_success,
        predicted_category=pred_cat,
        model_confidence=confidence,
        prediction_status=pred_status,
        verification_status="Under Review",
    )
