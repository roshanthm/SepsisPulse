"""Tests for Phase 8.2 core causal inference engine."""

from __future__ import annotations

import numpy as np
import pytest

from src.models.predict import SepsisPredictor


def _sample_patient_records() -> list[dict]:
    return [
        {"ICULOS": 1, "HR": 82.0, "O2Sat": 98.0, "Temp": 37.0, "SBP": 120.0, "MAP": 85.0, "Resp": 16.0, "Age": 62.0, "Gender": 1},
        {"ICULOS": 2, "HR": 88.0, "O2Sat": 97.0, "Temp": np.nan, "SBP": 115.0, "MAP": 82.0, "Resp": 18.0, "Age": 62.0, "Gender": 1},
        {"ICULOS": 3, "HR": 104.0, "O2Sat": 95.0, "Temp": 38.4, "SBP": 102.0, "MAP": 72.0, "Resp": 22.0, "Age": 62.0, "Gender": 1},
    ]


def test_model_loading_and_131_feature_alignment() -> None:
    predictor = SepsisPredictor()
    assert len(predictor.feature_cols) == 131
    assert len(set(predictor.feature_cols)) == 131
    assert predictor.booster.feature_name() == predictor.feature_cols


def test_invalid_and_duplicate_iculos_rejected() -> None:
    predictor = SepsisPredictor()
    with pytest.raises(ValueError, match="Duplicate ICULOS"):
        predictor.predict_at_hour(
            [{"ICULOS": 1, "HR": 80.0}, {"ICULOS": 1, "HR": 85.0}],
            target_iculos=1,
        )
    with pytest.raises(ValueError, match=">= 1"):
        predictor.predict_at_hour([{"ICULOS": 0, "HR": 80.0}], target_iculos=0)


def test_future_row_invariance_and_causal_replay() -> None:
    predictor = SepsisPredictor()
    records = _sample_patient_records()

    pred_h2_before = predictor.predict_at_hour(records[:2], target_iculos=2)
    pred_h2_after = predictor.predict_at_hour(records, target_iculos=2)
    assert pred_h2_before["uncalibrated_model_score"] == pred_h2_after["uncalibrated_model_score"]

    replay = predictor.replay_patient(records)
    assert [r["iculos"] for r in replay] == [1, 2, 3]
    for r in replay:
        assert 0.0 <= r["uncalibrated_model_score"] <= 1.0
        assert np.isfinite(r["uncalibrated_model_score"])


def test_shap_explanation_and_missing_preservation() -> None:
    predictor = SepsisPredictor()
    records = _sample_patient_records()
    prepared = predictor._prepare_patient_df(records)
    assert np.isnan(prepared.loc[1, "Temp"])
    assert np.isnan(prepared.loc[0, "WBC"])

    res = predictor.predict_at_hour(records, target_iculos=3, include_shap=True, top_k_shap=5)
    assert "top_shap_features" in res
    assert len(res["top_shap_features"]) == 5
    for item in res["top_shap_features"]:
        assert item["direction"] in {"increases_risk", "decreases_risk"}
        assert np.isfinite(item["shap_value"])
