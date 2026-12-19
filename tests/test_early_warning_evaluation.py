"""Synthetic tests for Phase 6 early-warning evaluation."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation.early_warning_evaluation import (
    evaluate_threshold,
    evaluate_warning_windows,
    group_alert_episodes,
)


def test_group_alert_episodes_and_cooldown() -> None:
    iculos = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    alerts = np.array([0, 1, 1, 0, 0, 1, 0, 0, 0, 1])

    eps_no_cd = group_alert_episodes(iculos, alerts, cooldown_hours=0)
    assert eps_no_cd == [(2, 3), (6, 6), (10, 10)]

    # Gap between 3 and 6 is 3 <= 6 -> merged; gap between 6 and 10 is 4 <= 6 -> merged
    eps_cd6 = group_alert_episodes(iculos, alerts, cooldown_hours=6)
    assert eps_cd6 == [(2, 10)]


def test_evaluate_threshold_lead_time_and_false_alarms() -> None:
    # p1: eligible positive, first_pos=10 -> onset_ref=16, first_alert=12 -> lead=4
    # p2: starts at 1 -> excluded from lead-time
    # p3: negative, 24 hours, 2 alert episodes -> 2.0 fp_episodes_per_patient_day
    rows = []
    for h in range(1, 20):
        rows.append({"patient_id": "p1", "ICULOS": h, "SepsisLabel": 1 if h >= 10 else 0})
    for h in range(1, 10):
        rows.append({"patient_id": "p2", "ICULOS": h, "SepsisLabel": 1})
    for h in range(1, 25):
        rows.append({"patient_id": "p3", "ICULOS": h, "SepsisLabel": 0})

    df = pd.DataFrame(rows)
    probs = np.zeros(len(df), dtype=np.float64)
    # p1 alert at ICULOS 12
    probs[(df["patient_id"] == "p1") & (df["ICULOS"] == 12)] = 0.8
    # p2 alert at ICULOS 2
    probs[(df["patient_id"] == "p2") & (df["ICULOS"] == 2)] = 0.8
    # p3 alerts at ICULOS 3 and 10 (2 separate episodes)
    probs[(df["patient_id"] == "p3") & (df["ICULOS"].isin([3, 10]))] = 0.8

    res = evaluate_threshold(df, probs, threshold=0.5, cooldown_hours=0)
    assert res["pos_patients"] == 2
    assert res["detected_pos_patients"] == 2
    assert res["starts_at_1_excluded"] == 1
    assert res["eligible_pos_patients"] == 1
    assert res["pre_onset_alerts"] == 1
    assert res["lead_time_hours"]["median"] == 4.0
    assert res["neg_patients"] == 1
    assert res["neg_patient_days"] == 1.0
    assert res["fp_episodes"] == 2
    assert res["fp_episodes_per_patient_day"] == 2.0


def test_evaluate_warning_windows_buckets() -> None:
    rows = []
    # p1: onset_ref=46 (first_pos=40), alert at 10 (lead=36, >24h) and 42 (lead=4, <=6h)
    for h in range(1, 50):
        rows.append({"patient_id": "p1", "ICULOS": h, "SepsisLabel": 1 if h >= 40 else 0})
    # p2: onset_ref=26 (first_pos=20), alert at 28 (at_or_after_onset)
    for h in range(1, 30):
        rows.append({"patient_id": "p2", "ICULOS": h, "SepsisLabel": 1 if h >= 20 else 0})
    # p3: starts at 1 -> excluded
    for h in range(1, 10):
        rows.append({"patient_id": "p3", "ICULOS": h, "SepsisLabel": 1})

    df = pd.DataFrame(rows)
    probs = np.zeros(len(df), dtype=np.float64)
    probs[(df["patient_id"] == "p1") & (df["ICULOS"].isin([10, 42]))] = 0.8
    probs[(df["patient_id"] == "p2") & (df["ICULOS"] == 28)] = 0.8
    probs[(df["patient_id"] == "p3") & (df["ICULOS"] == 1)] = 0.8

    res = evaluate_warning_windows(df, probs, threshold=0.5, cooldown_hours=0)
    assert res["starts_at_1_excluded"] == 1
    assert res["eligible_pos_patients"] == 2
    assert res["first_alert_buckets"]["earlier_than_24h"] == 1
    assert res["first_alert_buckets"]["at_or_after_onset"] == 1
    assert res["window_sensitivity"]["within_6h"] == 0.5
    assert res["pos_pre24h_fp_episodes"] == 1
