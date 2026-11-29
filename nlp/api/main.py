"""HYGIA Food-Safety Intelligence Platform - NLP Service Entrypoint.

Provides FastAPI application instance with complaint classification routes.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.complaints import router as complaints_router

app = FastAPI(
    title="HYGIA Food-Safety NLP Service",
    description=(
        "NLP and complaint intelligence microservice for HYGIA food-safety platform. "
        "Provides real-time categorization of food-safety issues and citizen complaints "
        "into canonical categories based on Hyderabad restaurant surveillance data."
    ),
    version="1.0.0",
)

# Enable CORS for local team backend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(complaints_router)


@app.get("/", tags=["Health"])
def root():
    """Service root banner and operational status."""
    return {
        "service": "HYGIA Food-Safety NLP Service",
        "version": "1.0.0",
        "status": "online",
        "docs_url": "/docs",
        "openapi_url": "/openapi.json",
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Healthcheck endpoint for orchestrator and container probes."""
    return {
        "status": "healthy",
        "module": "nlp",
        "supported_categories": [
            "Expired food",
            "Improper storage",
            "Kitchen hygiene",
            "Pest infestation",
            "Staff hygiene",
        ],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="127.0.0.1", port=8000, reload=True)
