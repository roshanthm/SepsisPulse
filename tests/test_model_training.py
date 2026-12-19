"""Synthetic tests for Phase 5 LightGBM training and evaluation."""

from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.models.train_model import (
    NON_FEATURE_COLS,
    get_feature_columns,
    split_patients,
    train_and_evaluate,
)


def _make_synthetic_features(n_patients: int = 40, hours: int = 6) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []
    for i in range(n_patients):
        pid = f"p{i:03d}"
        is_pos = i % 5 == 0
        for h in range(1, hours + 1):
            label = 1 if (is_pos and h >= hours - 1) else 0
            hr = 115.0 + rng.normal(0, 5) if label == 1 else 75.0 + rng.normal(0, 5)
            rows.append({
                "patient_id": pid,
                "cohort": "A" if i % 2 == 0 else "B",
                "ICULOS": h,
                "HR": hr,
                "O2Sat": np.nan if h == 1 else 98.0,
                "SepsisLabel": label,
            })
    return pd.DataFrame(rows)


def test_feature_exclusion_and_patient_split() -> None:
    df = _make_synthetic_features()
    feats = get_feature_columns(list(df.columns))
    assert NON_FEATURE_COLS.isdisjoint(set(feats))
    assert feats == ["HR", "O2Sat"]

    tr, va, te = split_patients(df, seed=42)
    assert tr.isdisjoint(va) and tr.isdisjoint(te) and va.isdisjoint(te)
    assert len(tr | va | te) == 40


def test_train_reload_and_prediction_bounds(tmp_path: Path) -> None:
    df = _make_synthetic_features(n_patients=50, hours=6)
    feat_path = tmp_path / "features.csv.gz"
    model_path = tmp_path / "model.txt"
    meta_path = tmp_path / "meta.json"
    df.to_csv(feat_path, index=False, compression="gzip")

    meta = train_and_evaluate(
        features_path=feat_path,
        model_path=model_path,
        metadata_path=meta_path,
        seed=42,
        num_boost_round=20,
    )
    assert model_path.exists()
    assert meta_path.exists()

    booster = lgb.Booster(model_file=str(model_path))
    saved_meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert booster.feature_name() == saved_meta["features"]
    assert NON_FEATURE_COLS.isdisjoint(set(saved_meta["features"]))

    preds = booster.predict(df[saved_meta["features"]])
    assert np.all(np.isfinite(preds))
    assert np.all((preds >= 0.0) & (preds <= 1.0))
    assert 0.0 <= meta["test_metrics"]["auroc"] <= 1.0
