"""Causal, patient-isolated time-series feature engineering for SepsisPulse."""

from __future__ import annotations

import gzip
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

VITAL_COLS: list[str] = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp"]
LAB_TRACK_COLS: list[str] = [
    "WBC", "Lactate", "Creatinine", "Bilirubin_total", "Platelets",
    "Glucose", "BUN", "Potassium", "Hgb", "pH", "FiO2",
]


def _hours_since_last_obs(series: pd.Series) -> np.ndarray:
    """Compute causal hours since last non-NaN observation (NaN until first obs)."""
    vals = series.to_numpy()
    out = np.full(len(vals), np.nan, dtype=np.float64)
    last_idx: int | None = None
    for i, v in enumerate(vals):
        if not np.isnan(v):
            last_idx = i
            out[i] = 0.0
        elif last_idx is not None:
            out[i] = float(i - last_idx)
    return out


def compute_patient_features(patient_df: pd.DataFrame) -> pd.DataFrame:
    """Compute strictly causal time-series features for a single patient."""
    df = patient_df.sort_values("ICULOS", kind="mergesort").reset_index(drop=True)
    new_cols: dict[str, Any] = {}

    for col in VITAL_COLS:
        s = df[col].astype(np.float64)
        new_cols[f"{col}_prev1"] = s.shift(1)
        new_cols[f"{col}_diff1"] = s - s.shift(1)
        new_cols[f"{col}_roll3_mean"] = s.rolling(window=3, min_periods=1).mean()
        r6_mean = s.rolling(window=6, min_periods=1).mean()
        new_cols[f"{col}_roll6_mean"] = r6_mean
        new_cols[f"{col}_roll12_mean"] = s.rolling(window=12, min_periods=1).mean()
        new_cols[f"{col}_roll6_min"] = s.rolling(window=6, min_periods=1).min()
        new_cols[f"{col}_roll6_max"] = s.rolling(window=6, min_periods=1).max()
        new_cols[f"{col}_trend6"] = s - r6_mean
        new_cols[f"{col}_isna"] = s.isna().astype(np.int8)
        new_cols[f"{col}_hours_since_obs"] = _hours_since_last_obs(s)

    for col in LAB_TRACK_COLS:
        s = df[col].astype(np.float64)
        new_cols[f"{col}_isna"] = s.isna().astype(np.int8)
        new_cols[f"{col}_hours_since_obs"] = _hours_since_last_obs(s)

    feat_df = pd.DataFrame(new_cols, index=df.index)
    return pd.concat([df, feat_df], axis=1)


def run_feature_engineering(
    input_path: Path,
    output_path: Path,
    summary_path: Path | None = None,
    chunksize: int = 50_000,
) -> dict[str, Any]:
    """Stream processed dataset, compute per-patient features, and write output."""
    t0 = time.perf_counter()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_rows = 0
    total_patients = 0
    total_cols = 0
    remainder_df = pd.DataFrame()

    with gzip.open(output_path, "wt", encoding="utf-8", newline="") as gz_out:
        wrote_header = False
        for chunk in pd.read_csv(input_path, chunksize=chunksize):
            if not remainder_df.empty:
                chunk = pd.concat([remainder_df, chunk], ignore_index=True)

            last_pid = chunk["patient_id"].iloc[-1]
            # Hold back the last patient in case it spans into the next chunk
            split_mask = chunk["patient_id"] == last_pid
            if split_mask.all():
                remainder_df = chunk
                continue

            remainder_df = chunk.loc[split_mask].copy()
            process_df = chunk.loc[~split_mask]

            out_parts = []
            for _, p_df in process_df.groupby("patient_id", sort=False):
                out_parts.append(compute_patient_features(p_df))
                total_patients += 1

            if out_parts:
                batch_out = pd.concat(out_parts, ignore_index=True)
                batch_out.to_csv(gz_out, index=False, header=not wrote_header)
                wrote_header = True
                total_rows += len(batch_out)
                total_cols = batch_out.shape[1]

        # Flush final buffered patient(s)
        if not remainder_df.empty:
            out_parts = []
            for _, p_df in remainder_df.groupby("patient_id", sort=False):
                out_parts.append(compute_patient_features(p_df))
                total_patients += 1
            if out_parts:
                batch_out = pd.concat(out_parts, ignore_index=True)
                batch_out.to_csv(gz_out, index=False, header=not wrote_header)
                total_rows += len(batch_out)
                total_cols = batch_out.shape[1]

    elapsed = round(time.perf_counter() - t0, 2)
    summary = {
        "total_patients": total_patients,
        "total_rows": total_rows,
        "total_columns": total_cols,
        "engineered_features_added": len(VITAL_COLS) * 10 + len(LAB_TRACK_COLS) * 2,
        "elapsed_seconds": elapsed,
    }
    if summary_path is not None:
        summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    base = Path(r"F:\SepsisPulse\dataset\processed")
    res = run_feature_engineering(
        input_path=base / "sepsis_processed.csv.gz",
        output_path=base / "sepsis_features.csv.gz",
        summary_path=base / "feature_engineering_summary.json",
    )
    print(json.dumps(res, indent=2))
