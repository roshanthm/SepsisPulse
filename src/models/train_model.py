"""Phase 5: Patient-level LightGBM training and evaluation for SepsisPulse."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

NON_FEATURE_COLS: set[str] = {"patient_id", "cohort", "ICULOS", "SepsisLabel"}
TARGET_COL: str = "SepsisLabel"
DEFAULT_SEED: int = 42


def get_feature_columns(columns: list[str]) -> list[str]:
    """Return ordered list of model input features, excluding IDs and target."""
    return [c for c in columns if c not in NON_FEATURE_COLS]


def split_patients(
    df: pd.DataFrame,
    seed: int = DEFAULT_SEED,
) -> tuple[set[str], set[str], set[str]]:
    """Split patient_ids into 70% train, 15% val, 15% test, stratified by sepsis status."""
    patient_labels = df.groupby("patient_id", sort=True)[TARGET_COL].max()
    pids = patient_labels.index.to_numpy()
    y_pat = patient_labels.to_numpy()

    train_pids, temp_pids, _, temp_y = train_test_split(
        pids, y_pat, test_size=0.30, stratify=y_pat, random_state=seed
    )
    val_pids, test_pids = train_test_split(
        temp_pids, test_size=0.50, stratify=temp_y, random_state=seed
    )

    train_set = set(train_pids.tolist())
    val_set = set(val_pids.tolist())
    test_set = set(test_pids.tolist())

    assert train_set.isdisjoint(val_set)
    assert train_set.isdisjoint(test_set)
    assert val_set.isdisjoint(test_set)
    return train_set, val_set, test_set


def _split_stats(df: pd.DataFrame, name: str) -> dict[str, Any]:
    pat_pos = df.groupby("patient_id")[TARGET_COL].max()
    n_pat = int(len(pat_pos))
    n_pos_pat = int(pat_pos.sum())
    n_rows = int(len(df))
    n_pos_rows = int(df[TARGET_COL].sum())
    return {
        "split": name,
        "patients": n_pat,
        "positive_patients": n_pos_pat,
        "negative_patients": n_pat - n_pos_pat,
        "rows": n_rows,
        "positive_rows": n_pos_rows,
        "negative_rows": n_rows - n_pos_rows,
    }


def evaluate_predictions(
    y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5
) -> dict[str, Any]:
    """Compute imbalanced classification and calibration metrics."""
    y_pred = (y_prob >= threshold).astype(np.int8)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=5, strategy="uniform")

    return {
        "threshold": threshold,
        "auroc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "auprc": round(float(average_precision_score(y_true, y_prob)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall_sensitivity": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "specificity": round(specificity, 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "calibration": {
            "mean_predicted_prob": round(float(np.mean(y_prob)), 4),
            "observed_positive_rate": round(float(np.mean(y_true)), 4),
            "bin_observed": [round(float(x), 4) for x in prob_true],
            "bin_predicted": [round(float(x), 4) for x in prob_pred],
        },
    }


def train_and_evaluate(
    features_path: Path,
    model_path: Path,
    metadata_path: Path,
    seed: int = DEFAULT_SEED,
    num_boost_round: int = 1000,
) -> dict[str, Any]:
    """Load engineered features, split by patient, train LightGBM, and evaluate on test."""
    t0 = time.perf_counter()

    # Read header first to set compact dtypes
    cols = list(pd.read_csv(features_path, nrows=0).columns)
    feature_cols = get_feature_columns(cols)
    dtypes: dict[str, Any] = {"patient_id": "string", "cohort": "string", "ICULOS": "int32", TARGET_COL: "int8"}
    for c in feature_cols:
        dtypes[c] = "float32"

    df = pd.read_csv(features_path, dtype=dtypes)

    train_pids, val_pids, test_pids = split_patients(df, seed=seed)
    train_df = df[df["patient_id"].isin(train_pids)]
    val_df = df[df["patient_id"].isin(val_pids)]
    test_df = df[df["patient_id"].isin(test_pids)]

    split_summary = [
        _split_stats(train_df, "train"),
        _split_stats(val_df, "validation"),
        _split_stats(test_df, "test"),
    ]

    X_train, y_train = train_df[feature_cols], train_df[TARGET_COL].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df[TARGET_COL].to_numpy()
    X_test, y_test = test_df[feature_cols], test_df[TARGET_COL].to_numpy()

    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = round(neg_count / pos_count, 4) if pos_count > 0 else 1.0

    params: dict[str, Any] = {
        "objective": "binary",
        "metric": "auc",
        "learning_rate": 0.05,
        "num_leaves": 63,
        "min_child_samples": 50,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "scale_pos_weight": scale_pos_weight,
        "seed": seed,
        "n_jobs": -1,
        "verbose": -1,
    }

    train_ds = lgb.Dataset(X_train, label=y_train)
    val_ds = lgb.Dataset(X_val, label=y_val, reference=train_ds)

    booster = lgb.train(
        params,
        train_ds,
        num_boost_round=num_boost_round,
        valid_sets=[train_ds, val_ds],
        valid_names=["train", "val"],
        callbacks=[lgb.early_stopping(stopping_rounds=50, verbose=False)],
    )

    test_probs = booster.predict(X_test, num_iteration=booster.best_iteration)
    test_metrics = evaluate_predictions(y_test, test_probs, threshold=0.5)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    booster.save_model(str(model_path))

    metadata = {
        "model_format": "lightgbm_text",
        "model_path": str(model_path),
        "target": TARGET_COL,
        "split_seed": seed,
        "feature_count": len(feature_cols),
        "features": feature_cols,
        "splits": split_summary,
        "training_config": params,
        "best_iteration": int(booster.best_iteration),
        "test_metrics": test_metrics,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    base = Path(r"F:\SepsisPulse")
    meta = train_and_evaluate(
        features_path=base / "dataset" / "processed" / "sepsis_features.csv.gz",
        model_path=base / "models" / "sepsispulse_lightgbm.txt",
        metadata_path=base / "models" / "sepsispulse_lightgbm_metadata.json",
    )
    print(json.dumps({k: v for k, v in meta.items() if k != "features"}, indent=2))
