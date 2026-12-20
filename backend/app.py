"""FastAPI inference backend with SQLite patient & observation storage."""

from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.database import DEFAULT_DB_PATH, OBSERVATION_COLS, PatientStorage
from backend.physionet import list_physionet_patients, load_physionet_patient
from backend.schemas import (
    AlertListResponse,
    AlertPolicyResponse,
    AlertResponse,
    EvaluateAlertsRequest,
    HealthResponse,
    HourlyObservation,
    PatientCreateRequest,
    PatientListResponse,
    PatientResponse,
    PredictionResponse,
    PredictRequest,
    ReplayResponse,
    StoredPredictOptions,
)
from src.alerts.alert_engine import AlertPolicy, evaluate_patient_alerts
from src.models.predict import INPUT_COLUMNS, SepsisPredictor


def _to_predictor_records(req: PredictRequest) -> list[dict[str, Any]]:
    rows = []
    for obs in req.records:
        d = obs.model_dump()
        rows.append({k: (np.nan if v is None else v) for k, v in d.items()})
    return rows


def _reconstruct_inference_records(
    patient: dict[str, Any], observations: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Reconstruct exact 40 INPUT_COLUMNS from stored patient profile and observations."""
    static_map = {
        "Age": patient.get("age"),
        "Gender": patient.get("gender"),
        "Unit1": patient.get("unit1"),
        "Unit2": patient.get("unit2"),
        "HospAdmTime": patient.get("hosp_adm_time"),
    }
    records: list[dict[str, Any]] = []
    for obs in observations:
        row: dict[str, Any] = {"ICULOS": int(obs["ICULOS"])}
        for col in OBSERVATION_COLS:
            v = obs.get(col)
            row[col] = np.nan if v is None else v
        for col, v in static_map.items():
            row[col] = np.nan if v is None else v
        # Ensure exact 40-column coverage
        records.append({c: row[c] for c in INPUT_COLUMNS})
    return records


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_path = Path(os.environ.get("SEPSISPULSE_DB_PATH", str(DEFAULT_DB_PATH)))
    app.state.storage = PatientStorage(db_path=db_path)
    try:
        app.state.predictor = SepsisPredictor()
    except Exception:
        app.state.predictor = None
    yield


app = FastAPI(title="SepsisPulse Inference API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_predictor() -> SepsisPredictor:
    predictor = getattr(app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="Model is unavailable")
    return predictor


def _get_storage() -> PatientStorage:
    storage = getattr(app.state, "storage", None)
    if storage is None:
        raise HTTPException(status_code=503, detail="Storage is unavailable")
    return storage


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    predictor = getattr(app.state, "predictor", None)
    return HealthResponse(
        status="ok" if predictor is not None else "degraded",
        model_ready=predictor is not None,
        model_name="sepsispulse_lightgbm",
        feature_count=len(predictor.feature_cols) if predictor is not None else None,
    )


@app.post("/patients", response_model=PatientResponse, status_code=201)
def create_patient(req: PatientCreateRequest) -> PatientResponse:
    storage = _get_storage()
    pid = storage.create_patient(
        age=req.age,
        gender=req.gender,
        unit1=req.unit1,
        unit2=req.unit2,
        hosp_adm_time=req.hosp_adm_time,
    )
    pat = storage.get_patient(pid)
    return PatientResponse(**pat)


@app.get("/patients", response_model=PatientListResponse)
def list_patients(limit: int = 100, offset: int = 0) -> PatientListResponse:
    storage = _get_storage()
    return PatientListResponse(patients=[PatientResponse(**p) for p in storage.list_patients(limit, offset)])


@app.get("/patients/{patient_id}", response_model=PatientResponse)
def get_patient(patient_id: str) -> PatientResponse:
    storage = _get_storage()
    pat = storage.get_patient(patient_id)
    if pat is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return PatientResponse(**pat)


@app.post("/patients/{patient_id}/observations", status_code=201)
def add_patient_observation(patient_id: str, obs: HourlyObservation) -> dict[str, Any]:
    storage = _get_storage()
    if storage.get_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    try:
        obs_id = storage.add_observation(patient_id, obs.model_dump())
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail=f"Observation for patient_id={patient_id} at ICULOS={obs.ICULOS} already exists",
        ) from exc
    return {"observation_id": obs_id, "patient_id": patient_id, "ICULOS": obs.ICULOS}


@app.get("/patients/{patient_id}/observations")
def get_patient_observations(patient_id: str) -> dict[str, Any]:
    storage = _get_storage()
    if storage.get_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"patient_id": patient_id, "observations": storage.get_observations(patient_id)}


@app.post("/patients/{patient_id}/predict", response_model=PredictionResponse)
def predict_stored_patient(
    patient_id: str, opts: StoredPredictOptions = StoredPredictOptions()
) -> PredictionResponse:
    storage = _get_storage()
    pat = storage.get_patient(patient_id)
    if pat is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    obs = storage.get_observations(patient_id)
    if not obs:
        raise HTTPException(status_code=400, detail="No observations recorded for patient")
    predictor = _get_predictor()

    records = _reconstruct_inference_records(pat, obs)
    latest_iculos = int(obs[-1]["ICULOS"])
    try:
        res = predictor.predict_at_hour(
            records,
            target_iculos=latest_iculos,
            include_shap=opts.include_shap,
            top_k_shap=opts.top_k_shap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage.add_prediction(
        patient_id=patient_id,
        iculos=res["iculos"],
        score_value=res["uncalibrated_model_score"],
    )
    return PredictionResponse(**res)


@app.post("/patients/{patient_id}/replay", response_model=ReplayResponse)
def replay_stored_patient(
    patient_id: str, opts: StoredPredictOptions = StoredPredictOptions()
) -> ReplayResponse:
    storage = _get_storage()
    pat = storage.get_patient(patient_id)
    if pat is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    obs = storage.get_observations(patient_id)
    if not obs:
        raise HTTPException(status_code=400, detail="No observations recorded for patient")
    predictor = _get_predictor()

    records = _reconstruct_inference_records(pat, obs)
    try:
        traj = predictor.replay_patient(
            records,
            include_shap=opts.include_shap,
            top_k_shap=opts.top_k_shap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Persist all replay predictions in a single atomic transaction
    with storage.transaction() as conn:
        for item in traj:
            conn.execute(
                """
                INSERT INTO predictions (patient_id, ICULOS, model_id, score_type, score_value, predicted_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'))
                """,
                (
                    patient_id,
                    int(item["iculos"]),
                    "sepsispulse_lightgbm",
                    "uncalibrated_model_score",
                    float(item["uncalibrated_model_score"]),
                ),
            )
    return ReplayResponse(trajectory=[PredictionResponse(**r) for r in traj])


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


@app.get("/alerts/policy", response_model=AlertPolicyResponse)
def get_alert_policy() -> AlertPolicyResponse:
    policy = AlertPolicy()
    return AlertPolicyResponse(
        threshold=policy.threshold,
        cooldown_hours=policy.cooldown_hours,
        consecutive_hours=policy.consecutive_hours,
        policy_version=policy.policy_version,
        is_experimental=policy.is_experimental,
        notes=policy.notes,
    )


@app.get("/alerts", response_model=AlertListResponse)
def list_all_alerts(
    status: str | None = Query(default=None, pattern="^(Active|Acknowledged|Resolved)$"),
    patient_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> AlertListResponse:
    storage = _get_storage()
    alerts = storage.list_alerts(
        status=status, patient_id=patient_id, limit=limit, offset=offset
    )
    return AlertListResponse(alerts=[AlertResponse(**a) for a in alerts])


@app.get("/patients/{patient_id}/alerts", response_model=AlertListResponse)
def list_patient_alerts_endpoint(
    patient_id: str,
    status: str | None = Query(default=None, pattern="^(Active|Acknowledged|Resolved)$"),
) -> AlertListResponse:
    storage = _get_storage()
    if storage.get_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    alerts = storage.list_patient_alerts(patient_id, status=status)
    return AlertListResponse(alerts=[AlertResponse(**a) for a in alerts])


@app.post("/patients/{patient_id}/alerts/evaluate", response_model=AlertListResponse)
def evaluate_patient_alerts_endpoint(
    patient_id: str, req: EvaluateAlertsRequest = EvaluateAlertsRequest()
) -> AlertListResponse:
    storage = _get_storage()
    if storage.get_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    default_policy = AlertPolicy()
    policy = AlertPolicy(
        threshold=req.threshold if req.threshold is not None else default_policy.threshold,
        cooldown_hours=(
            req.cooldown_hours
            if req.cooldown_hours is not None
            else default_policy.cooldown_hours
        ),
        consecutive_hours=(
            req.consecutive_hours
            if req.consecutive_hours is not None
            else default_policy.consecutive_hours
        ),
        policy_version=(
            req.policy_version
            if req.policy_version is not None
            else default_policy.policy_version
        ),
    )
    alerts = evaluate_patient_alerts(storage, patient_id, policy=policy)
    return AlertListResponse(alerts=[AlertResponse(**a) for a in alerts])


@app.post(
    "/patients/{patient_id}/alerts/{alert_id}/acknowledge",
    response_model=AlertResponse,
)
def acknowledge_patient_alert(patient_id: str, alert_id: str) -> AlertResponse:
    storage = _get_storage()
    if storage.get_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    try:
        updated = storage.acknowledge_alert(alert_id, patient_id=patient_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AlertResponse(**updated)


@app.get("/physionet/patients")
def get_physionet_patients(
    search: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    try:
        total, patients = list_physionet_patients(search=search, limit=limit, offset=offset)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"total": total, "patients": patients}


@app.get("/physionet/patients/{patient_id}")
def get_physionet_patient_detail(patient_id: str) -> dict[str, Any]:
    try:
        return load_physionet_patient(patient_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/physionet/patients/{patient_id}/replay", response_model=ReplayResponse)
def replay_physionet_patient(
    patient_id: str, opts: StoredPredictOptions = StoredPredictOptions()
) -> ReplayResponse:
    try:
        data = load_physionet_patient(patient_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    import pandas as pd

    predictor = _get_predictor()
    df_obs = pd.DataFrame(data["observations"]).apply(pd.to_numeric, errors="coerce")
    try:
        traj = predictor.replay_patient(
            df_obs,
            include_shap=opts.include_shap,
            top_k_shap=opts.top_k_shap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReplayResponse(trajectory=[PredictionResponse(**r) for r in traj])


@app.post(
    "/patients/{patient_id}/alerts/{alert_id}/resolve",
    response_model=AlertResponse,
)
def resolve_patient_alert(patient_id: str, alert_id: str) -> AlertResponse:
    storage = _get_storage()
    if storage.get_patient(patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    try:
        updated = storage.resolve_alert(alert_id, patient_id=patient_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return AlertResponse(**updated)


@app.get("/physionet/patients")
def get_physionet_patients(
    search: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    try:
        total, patients = list_physionet_patients(search=search, limit=limit, offset=offset)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"total": total, "patients": patients}


@app.get("/physionet/patients/{patient_id}")
def get_physionet_patient_detail(patient_id: str) -> dict[str, Any]:
    try:
        return load_physionet_patient(patient_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/physionet/patients/{patient_id}/replay", response_model=ReplayResponse)
def replay_physionet_patient(
    patient_id: str, opts: StoredPredictOptions = StoredPredictOptions()
) -> ReplayResponse:
    try:
        data = load_physionet_patient(patient_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    import pandas as pd

    predictor = _get_predictor()
    df_obs = pd.DataFrame(data["observations"]).apply(pd.to_numeric, errors="coerce")
    try:
        traj = predictor.replay_patient(
            df_obs,
            include_shap=opts.include_shap,
            top_k_shap=opts.top_k_shap,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ReplayResponse(trajectory=[PredictionResponse(**r) for r in traj])
