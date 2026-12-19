"""Synthetic tests for Phase 7 SHAP TreeExplainer."""

from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

from src.explainability.shap_explainer import compute_shap_explanations


def test_shap_dimensions_additivity_and_reproducibility() -> None:
    rng = np.random.default_rng(42)
    n = 60
    X = pd.DataFrame({
        "HR": rng.normal(85, 15, n),
        "Temp": np.where(rng.random(n) < 0.2, np.nan, rng.normal(37.2, 0.8, n)),
        "WBC_isna": rng.integers(0, 2, n),
    })
    y = ((X["HR"] > 95) | (X["Temp"] > 38.0)).astype(int)

    ds = lgb.Dataset(X, label=y)
    booster = lgb.train({"objective": "binary", "verbose": -1, "seed": 42}, ds, num_boost_round=15)

    feature_cols = ["HR", "Temp", "WBC_isna"]
    sv1, base1, probs1, margin1 = compute_shap_explanations(booster, X, feature_cols)
    sv2, base2, probs2, margin2 = compute_shap_explanations(booster, X, feature_cols)

    assert sv1.shape == (n, len(feature_cols))
    np.testing.assert_allclose(sv1, sv2, atol=1e-6)
    assert base1 == base2
    np.testing.assert_allclose(base1 + sv1.sum(axis=1), margin1, atol=1e-4)
    assert np.all((probs1 >= 0.0) & (probs1 <= 1.0))
