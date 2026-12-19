"""Synthetic tests for Phase 4 causal time-series feature engineering."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.data.preprocess import EXPECTED_COLUMNS
from src.features.feature_engineering import compute_patient_features, run_feature_engineering


def _make_processed_df(rows: list[dict]) -> pd.DataFrame:
    base_cols = ["patient_id", "cohort"] + EXPECTED_COLUMNS
    data = []
    for r in rows:
        row = {c: np.nan for c in base_cols}
        row["Age"] = 65.0
        row["Gender"] = 1
        row["HospAdmTime"] = -1.0
        row.update(r)
        data.append(row)
    return pd.DataFrame(data, columns=base_cols)


def test_rolling_and_missingness_correctness() -> None:
    df = _make_processed_df([
        {"patient_id": "p1", "cohort": "A", "ICULOS": 1, "HR": 80.0, "WBC": np.nan, "SepsisLabel": 0},
        {"patient_id": "p1", "cohort": "A", "ICULOS": 2, "HR": 90.0, "WBC": 12.0, "SepsisLabel": 0},
        {"patient_id": "p1", "cohort": "A", "ICULOS": 3, "HR": 100.0, "WBC": np.nan, "SepsisLabel": 1},
    ])
    out = compute_patient_features(df)
    assert np.isnan(out["HR_prev1"].iloc[0])
    assert out["HR_prev1"].iloc[1] == 80.0
    assert out["HR_diff1"].iloc[2] == 10.0
    assert out["HR_roll3_mean"].iloc[2] == 90.0
    assert out["HR_roll6_min"].iloc[2] == 80.0
    assert out["HR_roll6_max"].iloc[2] == 100.0
    assert out["WBC_isna"].tolist() == [1, 0, 1]
    assert np.isnan(out["WBC_hours_since_obs"].iloc[0])
    assert out["WBC_hours_since_obs"].iloc[1] == 0.0
    assert out["WBC_hours_since_obs"].iloc[2] == 1.0
    assert pd.isna(out["WBC"].iloc[2])  # Labs not forward-filled


def test_no_future_leakage_and_sepsis_label_isolation() -> None:
    df1 = _make_processed_df([
        {"patient_id": "p1", "cohort": "A", "ICULOS": 1, "HR": 80.0, "SepsisLabel": 0},
        {"patient_id": "p1", "cohort": "A", "ICULOS": 2, "HR": 85.0, "SepsisLabel": 0},
        {"patient_id": "p1", "cohort": "A", "ICULOS": 3, "HR": 150.0, "SepsisLabel": 1},
    ])
    df2 = df1.copy()
    df2.loc[2, "HR"] = 50.0
    df2.loc[1, "SepsisLabel"] = 1

    out1 = compute_patient_features(df1)
    out2 = compute_patient_features(df2)

    feat_cols = [c for c in out1.columns if c not in {"patient_id", "cohort", "ICULOS", "SepsisLabel"}]
    pd.testing.assert_frame_equal(out1.loc[:1, feat_cols], out2.loc[:1, feat_cols])


def test_patient_isolation_and_idempotency(tmp_path: Path) -> None:
    in_path = tmp_path / "in.csv.gz"
    out_path = tmp_path / "out.csv.gz"

    df = _make_processed_df([
        {"patient_id": "p1", "cohort": "A", "ICULOS": 1, "HR": 70.0, "SepsisLabel": 0},
        {"patient_id": "p1", "cohort": "A", "ICULOS": 2, "HR": 75.0, "SepsisLabel": 0},
        {"patient_id": "p2", "cohort": "B", "ICULOS": 1, "HR": 110.0, "SepsisLabel": 1},
    ])
    df.to_csv(in_path, index=False, compression="gzip")

    s1 = run_feature_engineering(in_path, out_path, chunksize=2)
    s2 = run_feature_engineering(in_path, out_path, chunksize=2)

    assert s1["total_rows"] == 3
    assert s2["total_rows"] == 3
    res_df = pd.read_csv(out_path)
    assert len(res_df) == 3
    assert res_df["patient_id"].tolist() == ["p1", "p1", "p2"]
    assert res_df["ICULOS"].tolist() == [1, 2, 1]
    assert np.isnan(res_df.loc[2, "HR_prev1"])  # p2 must not see p1's HR
