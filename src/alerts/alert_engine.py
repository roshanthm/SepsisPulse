"""Phase 10.1: Research-grade, idempotent clinical alert generation engine."""

from __future__ import annotations

import math
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from backend.database import PatientStorage


@dataclass(frozen=True)
class AlertPolicy:
    """Configurable experimental research alert policy.

    Note: SepsisPulse outputs uncalibrated LightGBM scores (0-1), not confirmed
    clinical probabilities or sepsis diagnoses. Phase 6/6.1 validation showed that
    naive thresholding produces substantial false-alarm episodes per patient-day,
    so threshold, cooldown_hours, and consecutive_hours are explicitly configured
    experimental parameters rather than clinically validated cutoffs.
    """

    threshold: float = 0.50
    cooldown_hours: int = 6
    consecutive_hours: int = 1
    policy_version: str = "experimental_v1"
    is_experimental: bool = True
    notes: str = (
        "Experimental research alert policy on uncalibrated LightGBM scores. "
        "Not a clinically validated alarm or sepsis diagnosis."
    )

    def __post_init__(self) -> None:
        if not (0.0 <= self.threshold <= 1.0):
            raise ValueError("threshold must be between 0.0 and 1.0")
        if self.cooldown_hours < 0:
            raise ValueError("cooldown_hours must be >= 0")
        if self.consecutive_hours < 1:
            raise ValueError("consecutive_hours must be >= 1")


def _parse_valid_score(raw: Any) -> float | None:
    """Return finite float in [0.0, 1.0], or None if invalid/missing."""
    if raw is None or isinstance(raw, bool):
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val) or not (0.0 <= val <= 1.0):
        return None
    return val


def evaluate_patient_alerts(
    storage: PatientStorage,
    patient_id: str,
    policy: AlertPolicy | None = None,
) -> list[dict[str, Any]]:
    """Idempotently evaluate persisted predictions for a patient under AlertPolicy.

    Reprocessing the same prediction history will not create duplicate alerts.
    """
    if policy is None:
        policy = AlertPolicy()

    if storage.get_patient(patient_id) is None:
        raise KeyError(f"Patient not found: {patient_id}")

    raw_preds = storage.get_predictions(patient_id)
    if not raw_preds:
        return storage.list_patient_alerts(patient_id)

    # Deduplicate by ICULOS deterministically (latest prediction_id wins) and skip invalid scores/ICULOS
    by_hour: dict[int, tuple[int, float, dict[str, Any]]] = {}
    for p in raw_preds:
        raw_iculos = p.get("ICULOS")
        if raw_iculos is None or isinstance(raw_iculos, bool):
            continue
        try:
            hour = int(raw_iculos)
        except (TypeError, ValueError):
            continue
        if hour < 1:
            continue

        score = _parse_valid_score(p.get("score_value"))
        if score is None:
            continue

        pred_id = int(p.get("prediction_id") or 0)
        prev = by_hour.get(hour)
        if prev is None or pred_id >= prev[0]:
            by_hour[hour] = (pred_id, score, p)

    sorted_hours = sorted(by_hour.keys())
    existing_alerts = storage.list_patient_alerts(patient_id)
    existing_keys = {
        (int(a["trigger_iculos"]), str(a["policy_version"])) for a in existing_alerts
    }

    last_trigger_iculos: int | None = (
        max(int(a["trigger_iculos"]) for a in existing_alerts)
        if existing_alerts
        else None
    )

    now = datetime.now(timezone.utc).isoformat()
    streak = 0
    prev_hour: int | None = None
    new_alerts: list[tuple[Any, ...]] = []

    for hour in sorted_hours:
        _, score, pred = by_hour[hour]

        if score >= policy.threshold:
            if prev_hour is not None and hour == prev_hour + 1:
                streak += 1
            else:
                streak = 1
        else:
            streak = 0

        prev_hour = hour

        if streak < policy.consecutive_hours:
            continue

        if (hour, policy.policy_version) in existing_keys:
            continue

        if (
            last_trigger_iculos is not None
            and policy.cooldown_hours > 0
            and (hour - last_trigger_iculos) < policy.cooldown_hours
        ):
            continue

        alert_id = str(uuid.uuid4())
        new_alerts.append(
            (
                alert_id,
                patient_id,
                hour,
                score,
                policy.threshold,
                policy.policy_version,
                "Active",
                now,
                None,
                None,
                int(pred["prediction_id"]),
                None,
            )
        )
        existing_keys.add((hour, policy.policy_version))
        last_trigger_iculos = hour

    if new_alerts:
        try:
            with storage.transaction() as conn:
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO alerts (
                        alert_id, patient_id, trigger_iculos, trigger_score,
                        threshold, policy_version, status, created_at,
                        acknowledged_at, resolved_at, prediction_id, explanation_ref
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    new_alerts,
                )
        except sqlite3.IntegrityError:
            pass

    return storage.list_patient_alerts(patient_id)
