"""FastAPI inference backend for SepsisPulse."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException

from backend.schemas import (
    HealthResponse,
    PredictionResponse,
    PredictRequest,
    ReplayResponse,
)
from src.models.predict import SepsisPredictor


def _to_predictor_records(req: PredictRequest) -> list[dict[str, Any]]:
    rows = []
    for obs in req.records:
        d = obs.model_dump()
        # Preserve None as np.nan so missing values are never converted to 0
        rows.append({k: (np.nan if v is None else v) for k, v in d.items()})
    return rows


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.predictor = SepsisPredictor()
    except Exception:
        app.state.predictor = None
    yield


app = FastAPI(title="SepsisPulse Inference API", version="0.1.0", lifespan=lifespan)


def _get_predictor() -> SepsisPredictor:
    predictor = getattr(app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="Model is unavailable")
    return predictor


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    predictor = getattr(app.state, "predictor", None)
    return HealthResponse(
        status="ok" if predictor is not None else "degraded",
        model_ready=predictor is not None,
        model_name="sepsispulse_lightgbm",
        feature_count=len(predictor.feature_cols) if predictor is not None else None,
    )


@app.post("/predict", response_model=PredictionResponse)
def predict(req: PredictRequest) -> PredictionResponse:
    predictor = _get_predictor()
    records = _to_predictor_records(req)
    latest_iculos = max(r.ICULOS for r in req.records)
    try:
        res = predictor.predict_at_hour(
            records,
            target_iculos=latest_iculos,
            include_shap=req.include_shap,
            top_k_shap=req.top_k_shap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return PredictionResponse(**res)


@app.post("/replay", response_model=ReplayResponse)
def replay(req: PredictRequest) -> ReplayResponse:
    predictor = _get_predictor()
    records = _to_predictor_records(req)
    try:
        res = predictor.replay_patient(
            records,
            include_shap=req.include_shap,
            top_k_shap=req.top_k_shap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReplayResponse(trajectory=[PredictionResponse(**r) for r in res])
