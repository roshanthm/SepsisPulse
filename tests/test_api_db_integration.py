"""Integration tests for Phase 8.5 SQLite + FastAPI backend."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app, _reconstruct_inference_records
from src.models.predict import INPUT_COLUMNS


def test_patient_observation_predict_and_replay_flow(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SEPSISPULSE_DB_PATH", str(tmp_path / "integration.db"))

    with TestClient(app) as client:
        # 1. Create patient
        p_resp = client.post("/patients", json={"age": 64.0, "gender": 1, "hosp_adm_time": -2.0})
        assert p_resp.status_code == 201
        pid = p_resp.json()["patient_id"]

        # 2. Retrieve & list patient
        assert client.get(f"/patients/{pid}").status_code == 200
        assert len(client.get("/patients").json()["patients"]) == 1
        assert client.get("/patients/missing-id").status_code == 404

        # 3. Add observations (out of order to test chronological retrieval, with NULL Temp)
        assert client.post(
            f"/patients/{pid}/observations",
            json={"ICULOS": 2, "HR": 92.0, "O2Sat": 96.0, "Temp": None},
        ).status_code == 201
        assert client.post(
            f"/patients/{pid}/observations",
            json={"ICULOS": 1, "HR": 80.0, "O2Sat": 98.0, "Temp": 37.0},
        ).status_code == 201

        # Duplicate ICULOS -> 409 Conflict
        assert client.post(
            f"/patients/{pid}/observations",
            json={"ICULOS": 1, "HR": 85.0},
        ).status_code == 409

        # Chronological retrieval & NULL preservation
        obs_list = client.get(f"/patients/{pid}/observations").json()["observations"]
        assert [o["ICULOS"] for o in obs_list] == [1, 2]
        assert obs_list[1]["Temp"] is None

        # Verify exact 40-column reconstruction
        pat = client.get(f"/patients/{pid}").json()
        reconstructed = _reconstruct_inference_records(pat, obs_list)
        assert len(reconstructed) == 2
        assert list(reconstructed[0].keys()) == INPUT_COLUMNS
        assert len(INPUT_COLUMNS) == 40

        # 4. Predict from stored observations + SHAP
        pred_resp = client.post(
            f"/patients/{pid}/predict",
            json={"include_shap": True, "top_k_shap": 5},
        )
        assert pred_resp.status_code == 200
        pred_body = pred_resp.json()
        assert pred_body["iculos"] == 2
        assert 0.0 <= pred_body["uncalibrated_model_score"] <= 1.0
        assert len(pred_body["top_shap_features"]) == 5

        # 5. Replay stored observations
        rep_resp = client.post(f"/patients/{pid}/replay", json={"include_shap": False})
        assert rep_resp.status_code == 200
        traj = rep_resp.json()["trajectory"]
        assert [t["iculos"] for t in traj] == [1, 2]

        # Verify predictions persisted in SQLite (1 from /predict + 2 from /replay)
        stored_preds = app.state.storage.get_predictions(pid)
        assert len(stored_preds) == 3
        assert all(p["score_type"] == "uncalibrated_model_score" for p in stored_preds)


def test_unknown_patient_and_empty_observations_errors(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SEPSISPULSE_DB_PATH", str(tmp_path / "errors.db"))
    with TestClient(app) as client:
        assert client.post("/patients/unknown/observations", json={"ICULOS": 1}).status_code == 404
        assert client.post("/patients/unknown/predict").status_code == 404
        assert client.post("/patients/unknown/replay").status_code == 404

        pid = client.post("/patients", json={}).json()["patient_id"]
        assert client.post(f"/patients/{pid}/predict").status_code == 400
        assert client.post(f"/patients/{pid}/replay").status_code == 400
