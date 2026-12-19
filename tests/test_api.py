"""API tests for Phase 8.3 FastAPI inference backend."""

from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from backend.app import app
from src.models.predict import SepsisPredictor


def _sample_payload(include_shap: bool = False) -> dict:
    return {
        "records": [
            {"ICULOS": 1, "HR": 82.0, "O2Sat": 98.0, "Temp": 37.0, "SBP": 120.0, "MAP": 85.0, "Resp": 16.0, "Age": 62.0, "Gender": 1},
            {"ICULOS": 2, "HR": 88.0, "O2Sat": 97.0, "Temp": None, "SBP": 115.0, "MAP": 82.0, "Resp": 18.0, "Age": 62.0, "Gender": 1},
            {"ICULOS": 3, "HR": 104.0, "O2Sat": 95.0, "Temp": 38.4, "SBP": 102.0, "MAP": 72.0, "Resp": 22.0, "Age": 62.0, "Gender": 1},
        ],
        "include_shap": include_shap,
        "top_k_shap": 5,
    }


def test_health_endpoint() -> None:
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["model_ready"] is True
        assert body["model_name"] == "sepsispulse_lightgbm"
        assert body["feature_count"] == 131


def test_predict_and_consistency_with_predictor() -> None:
    predictor = SepsisPredictor()
    payload = _sample_payload(include_shap=True)
    direct_records = [
        {k: (np.nan if v is None else v) for k, v in r.items()}
        for r in payload["records"]
    ]
    direct = predictor.predict_at_hour(direct_records, target_iculos=3, include_shap=True, top_k_shap=5)

    with TestClient(app) as client:
        resp = client.post("/predict", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["iculos"] == 3
        assert body["uncalibrated_model_score"] == direct["uncalibrated_model_score"]
        assert len(body["top_shap_features"]) == 5


def test_replay_endpoint() -> None:
    with TestClient(app) as client:
        resp = client.post("/replay", json=_sample_payload(include_shap=False))
        assert resp.status_code == 200
        traj = resp.json()["trajectory"]
        assert [item["iculos"] for item in traj] == [1, 2, 3]
        for item in traj:
            assert 0.0 <= item["uncalibrated_model_score"] <= 1.0


def test_validation_rejections() -> None:
    with TestClient(app) as client:
        # Empty records
        assert client.post("/predict", json={"records": []}).status_code == 422
        # Duplicate ICULOS
        dup = {"records": [{"ICULOS": 1, "HR": 80.0}, {"ICULOS": 1, "HR": 85.0}]}
        assert client.post("/predict", json=dup).status_code == 422
        # Invalid ICULOS (< 1)
        assert client.post("/predict", json={"records": [{"ICULOS": 0, "HR": 80.0}]}).status_code == 422
        # SepsisLabel forbidden
        assert client.post("/predict", json={"records": [{"ICULOS": 1, "SepsisLabel": 1}]}).status_code == 422


def test_model_unavailable_returns_503() -> None:
    with TestClient(app) as client:
        saved = app.state.predictor
        try:
            app.state.predictor = None
            assert client.get("/health").json()["model_ready"] is False
            assert client.post("/predict", json=_sample_payload()).status_code == 503
            assert client.post("/replay", json=_sample_payload()).status_code == 503
        finally:
            app.state.predictor = saved
