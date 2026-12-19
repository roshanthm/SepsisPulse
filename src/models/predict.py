"""Phase 8.2: Core causal inference engine for SepsisPulse."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.data.preprocess import EXPECTED_COLUMNS
from src.explainability.shap_explainer import compute_shap_explanations
from src.features.feature_engineering import compute_patient_features

PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH: Path = PROJECT_ROOT / "models" / "sepsispulse_lightgbm.txt"
DEFAULT_METADATA_PATH: Path = PROJECT_ROOT / "models" / "sepsispulse_lightgbm_metadata.json"
INPUT_COLUMNS: list[str] = [c for c in EXPECTED_COLUMNS if c != "SepsisLabel"]


class SepsisPredictor:
    """Reusable, causal LightGBM inference engine with optional SHAP explanations."""

    def __init__(
        self,
        model_path: Path | str | None = None,
        metadata_path: Path | str | None = None,
    ) -> None:
        resolved_model = model_path or os.environ.get("SEPSISPULSE_MODEL_PATH") or DEFAULT_MODEL_PATH
        resolved_meta = metadata_path or os.environ.get("SEPSISPULSE_METADATA_PATH") or DEFAULT_METADATA_PATH
        self.model_path = Path(resolved_model)
        self.metadata_path = Path(resolved_meta)

        if not self.model_path.is_file():
            raise FileNotFoundError(f"Model artifact not found: {self.model_path}")
        if not self.metadata_path.is_file():
            raise FileNotFoundError(f"Metadata artifact not found: {self.metadata_path}")

        meta = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self.feature_cols: list[str] = list(meta["features"])
        self.best_iteration: int = int(meta["best_iteration"])

        if len(self.feature_cols) != 131:
            raise ValueError(f"Expected 131 features, got {len(self.feature_cols)}")
        if len(set(self.feature_cols)) != 131:
            raise ValueError("Duplicate feature names found in metadata")

        self.booster = lgb.Booster(model_file=str(self.model_path))
        if self.booster.feature_name() != self.feature_cols:
            raise ValueError("Model feature names/order do not match metadata")

    def _prepare_patient_df(
        self, records: pd.DataFrame | list[dict[str, Any]]
    ) -> pd.DataFrame:
        df = records.copy() if isinstance(records, pd.DataFrame) else pd.DataFrame(records)
        if df.empty:
            raise ValueError("Patient records cannot be empty")
        if "ICULOS" not in df.columns:
            raise ValueError("Missing required column: ICULOS")
        if df["ICULOS"].isna().any():
            raise ValueError("ICULOS cannot contain missing values")
        if not pd.api.types.is_numeric_dtype(df["ICULOS"]):
            raise ValueError("ICULOS must be numeric")
        if (df["ICULOS"] < 1).any():
            raise ValueError("ICULOS values must be >= 1")
        if df["ICULOS"].duplicated().any():
            raise ValueError("Duplicate ICULOS values detected")

        for col in INPUT_COLUMNS:
            if col not in df.columns:
                df[col] = np.nan

        return df[INPUT_COLUMNS].sort_values("ICULOS", kind="mergesort").reset_index(drop=True)

    def predict_at_hour(
        self,
        records: pd.DataFrame | list[dict[str, Any]],
        target_iculos: int,
        include_shap: bool = False,
        top_k_shap: int = 5,
    ) -> dict[str, Any]:
        """Predict uncalibrated sepsis risk score at target_iculos using only ICULOS <= target_iculos."""
        df = self._prepare_patient_df(records)
        causal_df = df[df["ICULOS"] <= target_iculos].copy()
        if causal_df.empty or int(causal_df["ICULOS"].iloc[-1]) != int(target_iculos):
            raise ValueError(f"target_iculos={target_iculos} not found in patient records")

        feat_df = compute_patient_features(causal_df)
        X_row = feat_df.loc[feat_df["ICULOS"] == target_iculos, self.feature_cols]
        if list(X_row.columns) != self.feature_cols:
            raise ValueError("Reconstructed feature columns do not match model metadata")

        score = float(self.booster.predict(X_row, num_iteration=self.best_iteration)[0])
        result: dict[str, Any] = {
            "iculos": int(target_iculos),
            "uncalibrated_model_score": round(score, 6),
        }

        if include_shap:
            shap_vals, base_val, _, raw_margin = compute_shap_explanations(
                self.booster, X_row, self.feature_cols
            )
            row_sv = shap_vals[0]
            top_idx = np.argsort(np.abs(row_sv))[::-1][:top_k_shap]
            result["base_value_margin"] = round(float(base_val), 6)
            result["raw_margin"] = round(float(raw_margin[0]), 6)
            result["top_shap_features"] = [
                {
                    "feature": self.feature_cols[j],
                    "value": None if pd.isna(X_row.iloc[0, j]) else round(float(X_row.iloc[0, j]), 4),
                    "shap_value": round(float(row_sv[j]), 6),
                    "direction": "increases_risk" if row_sv[j] > 0 else "decreases_risk",
                }
                for j in top_idx
            ]
        return result

    def replay_patient(
        self,
        records: pd.DataFrame | list[dict[str, Any]],
        include_shap: bool = False,
        top_k_shap: int = 5,
    ) -> list[dict[str, Any]]:
        """Chronologically replay predictions across all available ICU hours."""
        df = self._prepare_patient_df(records)
        return [
            self.predict_at_hour(df, int(h), include_shap=include_shap, top_k_shap=top_k_shap)
            for h in df["ICULOS"].tolist()
        ]
