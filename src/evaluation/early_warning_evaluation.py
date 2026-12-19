"""Phase 6: Patient-level, lead-time, and false-alarm evaluation for SepsisPulse."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss

from src.models.train_model import TARGET_COL, split_patients


def group_alert_episodes(
    iculos: np.ndarray, alerts: np.ndarray, cooldown_hours: int = 0
) -> list[tuple[int, int]]:
    """Group consecutive (and optional cooldown-merged) alert hours into (start, end) ICULOS tuples."""
    episodes: list[tuple[int, int]] = []
    in_ep = False
    ep_start = 0
    ep_end = 0

    for h, is_alert in zip(iculos, alerts):
        h_int = int(h)
        if is_alert:
            if not in_ep:
                if episodes and (h_int - episodes[-1][1]) <= cooldown_hours:
                    ep_start, _ = episodes.pop()
                    in_ep = True
                    ep_end = h_int
                else:
                    in_ep = True
                    ep_start = h_int
                    ep_end = h_int
            else:
                ep_end = h_int
        else:
            if in_ep:
                episodes.append((ep_start, ep_end))
                in_ep = False
    if in_ep:
        episodes.append((ep_start, ep_end))
    return episodes


def evaluate_threshold(
    df: pd.DataFrame,
    probs: np.ndarray,
    threshold: float,
    cooldown_hours: int = 0,
) -> dict[str, Any]:
    """Compute patient-level detection, lead time, and false alarms per patient-day."""
    work = df[["patient_id", "ICULOS", TARGET_COL]].copy()
    work["alert"] = (probs >= threshold).astype(np.int8)

    pos_patients = 0
    neg_patients = 0
    detected_pos_patients = 0
    missed_pos_patients = 0

    starts_at_1_patients = 0
    eligible_pos_patients = 0
    pre_onset_alerts = 0
    at_or_after_onset_alerts = 0
    eligible_missed = 0
    lead_times: list[int] = []

    neg_patients_with_fp = 0
    fp_hours = 0
    fp_episodes_total = 0
    neg_total_hours = 0

    for _, p_df in work.groupby("patient_id", sort=False):
        p_df = p_df.sort_values("ICULOS", kind="mergesort")
        iculos = p_df["ICULOS"].to_numpy()
        labels = p_df[TARGET_COL].to_numpy()
        alerts = p_df["alert"].to_numpy()

        pos_mask = labels == 1
        if pos_mask.any():
            pos_patients += 1
            if alerts.any():
                detected_pos_patients += 1
            else:
                missed_pos_patients += 1

            first_pos_iculos = int(iculos[pos_mask][0])
            if labels[0] == 1:
                starts_at_1_patients += 1
            else:
                eligible_pos_patients += 1
                onset_ref = first_pos_iculos + 6
                if alerts.any():
                    first_alert_iculos = int(iculos[alerts == 1][0])
                    lead = onset_ref - first_alert_iculos
                    if lead > 0:
                        pre_onset_alerts += 1
                        lead_times.append(lead)
                    else:
                        at_or_after_onset_alerts += 1
                else:
                    eligible_missed += 1
        else:
            neg_patients += 1
            neg_total_hours += len(p_df)
            n_fp_h = int(alerts.sum())
            fp_hours += n_fp_h
            if n_fp_h > 0:
                neg_patients_with_fp += 1
                eps = group_alert_episodes(iculos, alerts, cooldown_hours=cooldown_hours)
                fp_episodes_total += len(eps)

    neg_patient_days = neg_total_hours / 24.0 if neg_total_hours > 0 else 0.0
    fp_per_patient_day = (fp_episodes_total / neg_patient_days) if neg_patient_days > 0 else 0.0
    fp_hours_per_patient_day = (fp_hours / neg_patient_days) if neg_patient_days > 0 else 0.0

    lt_arr = np.array(lead_times, dtype=np.int64) if lead_times else np.array([], dtype=np.int64)

    return {
        "threshold": threshold,
        "cooldown_hours": cooldown_hours,
        "pos_patients": pos_patients,
        "detected_pos_patients": detected_pos_patients,
        "missed_pos_patients": missed_pos_patients,
        "patient_sensitivity": round(detected_pos_patients / pos_patients, 4) if pos_patients else 0.0,
        "starts_at_1_excluded": starts_at_1_patients,
        "eligible_pos_patients": eligible_pos_patients,
        "pre_onset_alerts": pre_onset_alerts,
        "at_or_after_onset_alerts": at_or_after_onset_alerts,
        "eligible_missed": eligible_missed,
        "lead_time_hours": {
            "median": float(np.median(lt_arr)) if len(lt_arr) else None,
            "mean": round(float(lt_arr.mean()), 2) if len(lt_arr) else None,
            "p25": float(np.percentile(lt_arr, 25)) if len(lt_arr) else None,
            "p75": float(np.percentile(lt_arr, 75)) if len(lt_arr) else None,
        },
        "neg_patients": neg_patients,
        "neg_patients_with_fp": neg_patients_with_fp,
        "neg_patient_days": round(neg_patient_days, 2),
        "fp_hours": fp_hours,
        "fp_episodes": fp_episodes_total,
        "fp_episodes_per_patient_day": round(fp_per_patient_day, 4),
        "fp_hours_per_patient_day": round(fp_hours_per_patient_day, 4),
    }


def evaluate_warning_windows(
    df: pd.DataFrame,
    probs: np.ndarray,
    threshold: float,
    cooldown_hours: int = 0,
) -> dict[str, Any]:
    """Evaluate clinically relevant pre-onset warning windows (6h, 12h, 24h, 48h)."""
    work = df[["patient_id", "ICULOS", TARGET_COL]].copy()
    work["alert"] = (probs >= threshold).astype(np.int8)

    eligible_pos = 0
    starts_at_1 = 0
    # First-alert mutually exclusive buckets
    first_in_6h = 0
    first_in_12h = 0
    first_in_24h = 0
    first_before_24h = 0
    first_at_or_after = 0
    no_alert = 0

    # Any-alert-within-window sensitivity (6h, 12h, 24h, 48h)
    any_in_6h = 0
    any_in_12h = 0
    any_in_24h = 0
    any_in_48h = 0

    # False-alarm episodes in positive patients before the 24h warning window
    pos_pre24h_fp_episodes = 0
    pos_pre24h_hours = 0

    for _, p_df in work.groupby("patient_id", sort=False):
        p_df = p_df.sort_values("ICULOS", kind="mergesort")
        iculos = p_df["ICULOS"].to_numpy()
        labels = p_df[TARGET_COL].to_numpy()
        alerts = p_df["alert"].to_numpy()

        pos_mask = labels == 1
        if not pos_mask.any():
            continue
        if labels[0] == 1:
            starts_at_1 += 1
            continue

        eligible_pos += 1
        first_pos = int(iculos[pos_mask][0])
        onset_ref = first_pos + 6

        if not alerts.any():
            no_alert += 1
            continue

        alert_hours = iculos[alerts == 1]
        first_lead = onset_ref - int(alert_hours[0])
        if first_lead <= 0:
            first_at_or_after += 1
        elif first_lead <= 6:
            first_in_6h += 1
        elif first_lead <= 12:
            first_in_12h += 1
        elif first_lead <= 24:
            first_in_24h += 1
        else:
            first_before_24h += 1

        leads = onset_ref - alert_hours
        if np.any((leads > 0) & (leads <= 6)):
            any_in_6h += 1
        if np.any((leads > 0) & (leads <= 12)):
            any_in_12h += 1
        if np.any((leads > 0) & (leads <= 24)):
            any_in_24h += 1
        if np.any((leads > 0) & (leads <= 48)):
            any_in_48h += 1

        pre24_mask = iculos < (onset_ref - 24)
        if pre24_mask.any():
            pos_pre24h_hours += int(pre24_mask.sum())
            eps = group_alert_episodes(
                iculos[pre24_mask], alerts[pre24_mask], cooldown_hours=cooldown_hours
            )
            pos_pre24h_fp_episodes += len(eps)

    pre24_days = pos_pre24h_hours / 24.0 if pos_pre24h_hours > 0 else 0.0
    return {
        "threshold": threshold,
        "cooldown_hours": cooldown_hours,
        "starts_at_1_excluded": starts_at_1,
        "eligible_pos_patients": eligible_pos,
        "first_alert_buckets": {
            "within_6h": first_in_6h,
            "within_6_to_12h": first_in_12h,
            "within_12_to_24h": first_in_24h,
            "earlier_than_24h": first_before_24h,
            "at_or_after_onset": first_at_or_after,
            "no_alert": no_alert,
        },
        "window_sensitivity": {
            "within_6h": round(any_in_6h / eligible_pos, 4) if eligible_pos else 0.0,
            "within_12h": round(any_in_12h / eligible_pos, 4) if eligible_pos else 0.0,
            "within_24h": round(any_in_24h / eligible_pos, 4) if eligible_pos else 0.0,
            "within_48h": round(any_in_48h / eligible_pos, 4) if eligible_pos else 0.0,
        },
        "pos_pre24h_fp_episodes": pos_pre24h_fp_episodes,
        "pos_pre24h_days": round(pre24_days, 2),
        "pos_pre24h_fp_per_day": round(pos_pre24h_fp_episodes / pre24_days, 4) if pre24_days else 0.0,
    }


def run_phase6_evaluation(
    features_path: Path,
    model_path: Path,
    metadata_path: Path,
    output_json_path: Path,
) -> dict[str, Any]:
    """Run Phase 6 early-warning evaluation on validation and untouched test splits."""
    t0 = time.perf_counter()
    meta = json.loads(metadata_path.read_text(encoding="utf-8"))
    feature_cols: list[str] = meta["features"]
    seed: int = int(meta["split_seed"])

    dtypes: dict[str, Any] = {"patient_id": "string", "cohort": "string", "ICULOS": "int32", TARGET_COL: "int8"}
    for c in feature_cols:
        dtypes[c] = "float32"

    df = pd.read_csv(features_path, dtype=dtypes)
    _, val_pids, test_pids = split_patients(df, seed=seed)

    val_df = df[df["patient_id"].isin(val_pids)].copy()
    test_df = df[df["patient_id"].isin(test_pids)].copy()

    booster = lgb.Booster(model_file=str(model_path))
    val_probs = booster.predict(val_df[feature_cols], num_iteration=meta["best_iteration"])
    test_probs = booster.predict(test_df[feature_cols], num_iteration=meta["best_iteration"])

    thresholds = [0.10, 0.20, 0.30, 0.50, 0.70]
    val_results = [evaluate_threshold(val_df, val_probs, th, cooldown_hours=0) for th in thresholds]
    test_results = [evaluate_threshold(test_df, test_probs, th, cooldown_hours=0) for th in thresholds]
    test_cooldown6 = evaluate_threshold(test_df, test_probs, 0.50, cooldown_hours=6)

    y_test = test_df[TARGET_COL].to_numpy()
    prob_true, prob_pred = calibration_curve(y_test, test_probs, n_bins=10, strategy="uniform")

    report_data = {
        "validation_thresholds": val_results,
        "test_thresholds": test_results,
        "test_threshold_0_50_cooldown_6h": test_cooldown6,
        "validation_warning_windows": [
            evaluate_warning_windows(val_df, val_probs, th, cooldown_hours=0)
            for th in [0.30, 0.50, 0.70]
        ],
        "test_warning_windows": [
            evaluate_warning_windows(test_df, test_probs, th, cooldown_hours=0)
            for th in [0.30, 0.50, 0.70]
        ],
        "test_calibration_10bin": {
            "brier_score": round(float(brier_score_loss(y_test, test_probs)), 4),
            "mean_predicted_prob": round(float(np.mean(test_probs)), 4),
            "observed_positive_rate": round(float(np.mean(y_test)), 4),
            "bin_observed": [round(float(x), 4) for x in prob_true],
            "bin_predicted": [round(float(x), 4) for x in prob_pred],
        },
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_json_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")
    return report_data


if __name__ == "__main__":
    base = Path(r"F:\SepsisPulse")
    res = run_phase6_evaluation(
        features_path=base / "dataset" / "processed" / "sepsis_features.csv.gz",
        model_path=base / "models" / "sepsispulse_lightgbm.txt",
        metadata_path=base / "models" / "sepsispulse_lightgbm_metadata.json",
        output_json_path=base / "reports" / "phase6_evaluation_summary.json",
    )
    print(json.dumps(res, indent=2))
