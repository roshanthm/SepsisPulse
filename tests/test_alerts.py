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
