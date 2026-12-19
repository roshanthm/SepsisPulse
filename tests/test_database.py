"""Tests for Phase 8.4 SQLite patient, observation, and prediction storage."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from backend.database import PatientStorage


def test_patient_create_retrieve_and_list(tmp_path: Path) -> None:
    db = PatientStorage(tmp_path / "test.db")
    pid = db.create_patient(age=65.0, gender=1, hosp_adm_time=-2.0)
    pat = db.get_patient(pid)
    assert pat is not None
    assert pat["patient_id"] == pid
    assert pat["age"] == 65.0
    assert len(db.list_patients()) == 1


def test_observation_null_preservation_and_duplicate_prevention(tmp_path: Path) -> None:
    db = PatientStorage(tmp_path / "test.db")
    pid = db.create_patient(age=50.0, gender=0)

    db.add_observation(pid, {"ICULOS": 1, "HR": 82.0, "Temp": None})
    obs = db.get_observations(pid)
    assert len(obs) == 1
    assert obs[0]["HR"] == 82.0
    assert obs[0]["Temp"] is None
    assert obs[0]["WBC"] is None

    with pytest.raises(sqlite3.IntegrityError):
        db.add_observation(pid, {"ICULOS": 1, "HR": 90.0})

    with pytest.raises(ValueError, match="SepsisLabel"):
        db.add_observation(pid, {"ICULOS": 2, "SepsisLabel": 1})


def test_prediction_history_and_foreign_key_enforcement(tmp_path: Path) -> None:
    db = PatientStorage(tmp_path / "test.db")
    pid = db.create_patient()
    db.add_prediction(pid, iculos=1, score_value=0.42)
    preds = db.get_predictions(pid)
    assert len(preds) == 1
    assert preds[0]["score_type"] == "uncalibrated_model_score"
    assert preds[0]["score_value"] == 0.42

    with pytest.raises(sqlite3.IntegrityError):
        db.add_observation("nonexistent-id", {"ICULOS": 1, "HR": 80.0})


def test_transaction_rollback(tmp_path: Path) -> None:
    db = PatientStorage(tmp_path / "test.db")
    pid = db.create_patient()
    with pytest.raises(RuntimeError):
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO predictions (patient_id, ICULOS, model_id, score_type, score_value, predicted_at) VALUES (?, ?, ?, ?, ?, ?)",
                (pid, 1, "m", "uncalibrated_model_score", 0.5, "2026-01-01T00:00:00Z"),
            )
            raise RuntimeError("Simulated failure")
    assert db.get_predictions(pid) == []
