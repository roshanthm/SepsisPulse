"""Focused tests for Phase 10.1: Research-Grade Clinical Alert Engine."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app
from backend.database import PatientStorage
from src.alerts.alert_engine import AlertPolicy, evaluate_patient_alerts


def test_below_threshold_and_qualifying_prediction(tmp_path: Path) -> None:
    db_path = tmp_path / "alerts.db"
    storage = PatientStorage(db_path)
    pid = storage.create_patient(age=60.0, gender=1)

    storage.add_prediction(pid, 1, 0.25)
    alerts = evaluate_patient_alerts(storage, pid, AlertPolicy(threshold=0.50, cooldown_hours=6))
    assert alerts == []

    storage.add_prediction(pid, 2, 0.62)
    alerts = evaluate_patient_alerts(storage, pid, AlertPolicy(threshold=0.50, cooldown_hours=6))
    assert len(alerts) == 1
    assert alerts[0]["trigger_iculos"] == 2
    assert alerts[0]["trigger_score"] == 0.62
    assert alerts[0]["status"] == "Active"


def test_cooldown_and_idempotency(tmp_path: Path) -> None:
    db_path = tmp_path / "cooldown.db"
    storage = PatientStorage(db_path)
    pid = storage.create_patient(age=65.0, gender=0)

    # Hours 1, 3, 5 are within cooldown=6 of hour 1; hour 7 is outside cooldown
    for hr, score in [(1, 0.70), (3, 0.80), (5, 0.90), (7, 0.75)]:
        storage.add_prediction(pid, hr, score)

    policy = AlertPolicy(threshold=0.50, cooldown_hours=6)
    first = evaluate_patient_alerts(storage, pid, policy)
    assert [a["trigger_iculos"] for a in first] == [1, 7]

    # Re-evaluating identical history must not create duplicates
    second = evaluate_patient_alerts(storage, pid, policy)
    assert [a["alert_id"] for a in second] == [a["alert_id"] for a in first]


def test_missing_predictions_and_persistence_reopen(tmp_path: Path) -> None:
    db_path = tmp_path / "persist.db"
    storage = PatientStorage(db_path)
    pid1 = storage.create_patient(age=50.0, gender=1)
    pid2 = storage.create_patient(age=55.0, gender=0)

    # pid1 has no predictions
    assert evaluate_patient_alerts(storage, pid1) == []

    # pid2 has qualifying prediction
    storage.add_prediction(pid2, 4, 0.88)
    alerts = evaluate_patient_alerts(storage, pid2)
    assert len(alerts) == 1
    alert_id = alerts[0]["alert_id"]

    # Reopen storage from disk
    reopened = PatientStorage(db_path)
    loaded = reopened.get_alert(alert_id)
    assert loaded is not None
    assert loaded["patient_id"] == pid2
    assert loaded["trigger_score"] == 0.88


def test_alert_lifecycle_and_api_ownership(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SEPSISPULSE_DB_PATH", str(tmp_path / "api_alerts.db"))
    with TestClient(app) as client:
        policy_resp = client.get("/alerts/policy")
        assert policy_resp.status_code == 200
        assert policy_resp.json()["is_experimental"] is True

        p1 = client.post("/patients", json={"age": 70.0, "gender": 1}).json()["patient_id"]
        p2 = client.post("/patients", json={"age": 45.0, "gender": 0}).json()["patient_id"]

        # Seed predictions directly in DB for deterministic alert testing
        storage = PatientStorage(tmp_path / "api_alerts.db")
        storage.add_prediction(p1, 1, 0.72)

        eval_resp = client.post(f"/patients/{p1}/alerts/evaluate", json={})
        assert eval_resp.status_code == 200
        alerts = eval_resp.json()["alerts"]
        assert len(alerts) == 1
        aid = alerts[0]["alert_id"]

        # Cannot acknowledge p1's alert via p2's URL
        cross = client.post(f"/patients/{p2}/alerts/{aid}/acknowledge")
        assert cross.status_code == 404

        # Acknowledge p1's alert
        ack = client.post(f"/patients/{p1}/alerts/{aid}/acknowledge")
        assert ack.status_code == 200
        assert ack.json()["status"] == "Acknowledged"

        # Invalid transition: Acknowledged -> Acknowledged
        ack2 = client.post(f"/patients/{p1}/alerts/{aid}/acknowledge")
        assert ack2.status_code == 409

        # Resolve p1's alert
        res = client.post(f"/patients/{p1}/alerts/{aid}/resolve")
        assert res.status_code == 200
        assert res.json()["status"] == "Resolved"

        # Invalid transition: Resolved -> Resolved
        res2 = client.post(f"/patients/{p1}/alerts/{aid}/resolve")
        assert res2.status_code == 409

        # Global list with filter
        listed = client.get("/alerts", params={"status": "Resolved", "patient_id": p1})
        assert listed.status_code == 200
        assert len(listed.json()["alerts"]) == 1


def test_invalid_scores_rejected_safely(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "invalid_scores.db"
    storage = PatientStorage(db_path)
    pid = storage.create_patient(age=60.0, gender=1)

    # Mock get_predictions to return None, NaN, +inf, -inf, non-numeric, <0, >1, and one valid score
    fake_preds = [
        {"prediction_id": 1, "ICULOS": 1, "score_value": None},
        {"prediction_id": 2, "ICULOS": 2, "score_value": float("nan")},
        {"prediction_id": 3, "ICULOS": 3, "score_value": float("inf")},
        {"prediction_id": 4, "ICULOS": 4, "score_value": float("-inf")},
        {"prediction_id": 5, "ICULOS": 5, "score_value": "not-a-number"},
        {"prediction_id": 6, "ICULOS": 6, "score_value": -0.1},
        {"prediction_id": 7, "ICULOS": 7, "score_value": 1.2},
        {"prediction_id": 8, "ICULOS": None, "score_value": 0.9},
    ]
    monkeypatch.setattr(storage, "get_predictions", lambda _pid: fake_preds)
    alerts = evaluate_patient_alerts(storage, pid, AlertPolicy(threshold=0.50, cooldown_hours=6))
    assert alerts == []


def test_out_of_order_and_duplicate_iculos_deterministic(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "order_dup.db"
    storage = PatientStorage(db_path)
    pid = storage.create_patient(age=62.0, gender=0)

    # Insert real predictions so FK constraint on alerts.prediction_id is satisfied, then return them out-of-order
    storage.add_prediction(pid, 1, 0.10)
    storage.add_prediction(pid, 2, 0.20)
    storage.add_prediction(pid, 2, 0.85)
    storage.add_prediction(pid, 3, 0.90)
    real_preds = storage.get_predictions(pid)
    out_of_order = [real_preds[3], real_preds[1], real_preds[2], real_preds[0]]
    monkeypatch.setattr(storage, "get_predictions", lambda _pid: out_of_order)
    alerts = evaluate_patient_alerts(storage, pid, AlertPolicy(threshold=0.50, cooldown_hours=6))
    assert len(alerts) == 1
    assert alerts[0]["trigger_iculos"] == 2
    assert alerts[0]["trigger_score"] == 0.85


def test_concurrent_evaluation_no_duplicate_alerts(tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor

    db_path = tmp_path / "concurrent.db"
    storage = PatientStorage(db_path)
    pid = storage.create_patient(age=68.0, gender=1)
    storage.add_prediction(pid, 1, 0.82)
    storage.add_prediction(pid, 8, 0.91)

    policy = AlertPolicy(threshold=0.50, cooldown_hours=6)

    def _worker() -> list[dict]:
        worker_storage = PatientStorage(db_path)
        return evaluate_patient_alerts(worker_storage, pid, policy)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: _worker(), range(4)))

    for res in results:
        assert [a["trigger_iculos"] for a in res] == [1, 8]
    assert len(storage.list_patient_alerts(pid)) == 2
