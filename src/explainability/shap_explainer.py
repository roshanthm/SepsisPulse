"""Phase 7: SHAP TreeExplainer global and local explainability for SepsisPulse."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import lightgbm as lgb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from src.models.train_model import TARGET_COL, split_patients


def _categorize_feature(name: str) -> str:
    if name in {"Age", "Gender", "Unit1", "Unit2", "HospAdmTime"}:
        return "Demographics & Admin"
    if name.endswith("_isna") or name.endswith("_hours_since_obs"):
        return "Missingness & Staleness"
    if any(
        name.endswith(suf)
        for suf in ("_prev1", "_diff1", "_roll3_mean", "_roll6_mean", "_roll12_mean", "_roll6_min", "_roll6_max", "_trend6")
    ):
        return "Vital Trends & Rolling"
    if name in {"HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2"}:
        return "Current Vitals"
    return "Current Labs"


def compute_shap_explanations(
    booster: lgb.Booster,
    X: pd.DataFrame,
    feature_cols: list[str],
) -> tuple[np.ndarray, float, np.ndarray, np.ndarray]:
    """Compute SHAP values, verify additivity against raw margin, and return probs."""
    X_ordered = X[feature_cols]
    explainer = shap.TreeExplainer(booster)
    shap_values = explainer.shap_values(X_ordered)
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    base_value = float(np.atleast_1d(explainer.expected_value)[-1])

    raw_margin = booster.predict(X_ordered, raw_score=True)
    probs = booster.predict(X_ordered, raw_score=False)

    reconstructed = base_value + shap_values.sum(axis=1)
    max_additivity_err = float(np.max(np.abs(reconstructed - raw_margin)))
    if max_additivity_err > 1e-3:
        raise ValueError(f"SHAP additivity check failed: max_err={max_additivity_err}")

    return shap_values, base_value, probs, raw_margin


def run_phase7_shap(
    features_path: Path,
    model_path: Path,
    metadata_path: Path,
    figures_dir: Path,
    output_json_path: Path,
    seed: int = 42,
) -> dict[str, Any]:
    """Run global and local SHAP analysis on a reproducible test-set sample."""
    t0 = time.perf_counter()
    meta = json.loads(metadata_path.read_text(encoding="utf-8"))
    feature_cols: list[str] = meta["features"]

    dtypes: dict[str, Any] = {"patient_id": "string", "cohort": "string", "ICULOS": "int32", TARGET_COL: "int8"}
    for c in feature_cols:
        dtypes[c] = "float32"

    df = pd.read_csv(features_path, dtype=dtypes)
    _, _, test_pids = split_patients(df, seed=int(meta["split_seed"]))
    test_df = df[df["patient_id"].isin(test_pids)].copy()

    # Reproducible stratified sample of 2,000 test rows (500 positive, 1,500 negative)
    pos_sample = test_df[test_df[TARGET_COL] == 1].sample(n=500, random_state=seed)
    neg_sample = test_df[test_df[TARGET_COL] == 0].sample(n=1500, random_state=seed)
    sample_df = pd.concat([pos_sample, neg_sample], ignore_index=True)

    booster = lgb.Booster(model_file=str(model_path))
    X_sample = sample_df[feature_cols]
    shap_vals, base_val, probs, raw_margin = compute_shap_explanations(booster, X_sample, feature_cols)

    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    importance_df = pd.DataFrame({
        "feature": feature_cols,
        "mean_abs_shap": mean_abs,
        "mean_shap": np.mean(shap_vals, axis=0),
        "category": [_categorize_feature(f) for f in feature_cols],
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)

    cat_df = (
        importance_df.groupby("category", as_index=False)["mean_abs_shap"]
        .sum()
        .sort_values("mean_abs_shap", ascending=False)
    )

    figures_dir.mkdir(parents=True, exist_ok=True)
    # 1. Global SHAP beeswarm summary plot
    plt.figure(figsize=(10, 7))
    shap.summary_plot(shap_vals, X_sample, max_display=20, show=False)
    plt.tight_layout()
    plt.savefig(figures_dir / "shap_summary_beeswarm.png", dpi=150, bbox_inches="tight")
    plt.close()

    # 2. Global SHAP bar importance plot
    plt.figure(figsize=(10, 7))
    shap.summary_plot(shap_vals, X_sample, plot_type="bar", max_display=20, show=False)
    plt.tight_layout()
    plt.savefig(figures_dir / "shap_feature_importance.png", dpi=150, bbox_inches="tight")
    plt.close()

    # Local examples (anonymised)
    hi_idx = int(np.argmax(probs))
    lo_idx = int(np.argmin(probs))
    local_examples = []
    for label, idx in [("HighRisk_Example", hi_idx), ("LowRisk_Example", lo_idx)]:
        row_shap = shap_vals[idx]
        top_idx = np.argsort(np.abs(row_shap))[::-1][:5]
        top_feats = []
        for j in top_idx:
            val = X_sample.iloc[idx, j]
            top_feats.append({
                "feature": feature_cols[j],
                "value": None if pd.isna(val) else round(float(val), 4),
                "shap_value": round(float(row_shap[j]), 4),
                "direction": "increases_risk" if row_shap[j] > 0 else "decreases_risk",
            })
        local_examples.append({
            "example_id": label,
            "iculos": int(sample_df.iloc[idx]["ICULOS"]),
            "sepsis_label": int(sample_df.iloc[idx][TARGET_COL]),
            "raw_model_score": round(float(probs[idx]), 4),
            "raw_margin": round(float(raw_margin[idx]), 4),
            "base_value_margin": round(base_val, 4),
            "top_5_features": top_feats,
        })

    result = {
        "sample_size": len(sample_df),
        "sample_positive_rows": 500,
        "sample_negative_rows": 1500,
        "feature_count": len(feature_cols),
        "base_value_margin": round(base_val, 4),
        "top_20_features": [
            {
                "feature": r["feature"],
                "mean_abs_shap": round(float(r["mean_abs_shap"]), 4),
                "mean_shap": round(float(r["mean_shap"]), 4),
                "category": r["category"],
            }
            for _, r in importance_df.head(20).iterrows()
        ],
        "category_importance": [
            {"category": r["category"], "total_mean_abs_shap": round(float(r["mean_abs_shap"]), 4)}
            for _, r in cat_df.iterrows()
        ],
        "local_examples": local_examples,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    base = Path(r"F:\SepsisPulse")
    res = run_phase7_shap(
        features_path=base / "dataset" / "processed" / "sepsis_features.csv.gz",
        model_path=base / "models" / "sepsispulse_lightgbm.txt",
        metadata_path=base / "models" / "sepsispulse_lightgbm_metadata.json",
        figures_dir=base / "reports" / "figures",
        output_json_path=base / "reports" / "phase7_shap_summary.json",
    )
    print(json.dumps(res, indent=2))
