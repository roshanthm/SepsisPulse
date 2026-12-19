# SepsisPulse — System Architecture

## Pipeline Overview

SepsisPulse is structured as a modular, leakage-free clinical time-series ML pipeline:

```text
PhysioNet 2019 (.psv)
   │
   ▼  [src/data/preprocess.py]
Processed Dataset (sepsis_processed.csv.gz) + Patient Manifest
   │
   ▼  [src/features/feature_engineering.py]
Causal Time-Series Features (sepsis_features.csv.gz, 135 cols)
   │
   ▼  [src/models/train_model.py]
LightGBM Model (models/sepsispulse_lightgbm.txt) + Metadata
   │
   ▼  [src/evaluation/early_warning_evaluation.py]
Patient-Level, Lead-Time, Warning-Window & False-Alarm Metrics
```

## Design Principles

- **Patient-Level Isolation:** All splits (`train` / `validation` / `test`) and rolling feature computations are strictly isolated by `patient_id`.
- **Causal Feature Computation:** Features at ICU hour `t` use only observations from `ICULOS <= t` (no backward-fill, no future-row leakage).
- **Explicit Missingness:** Raw `NaN` values are preserved alongside `_isna` indicators and `_hours_since_obs` staleness features.
- **Target Separation:** `SepsisLabel`, `patient_id`, `cohort`, and `ICULOS` are never used as model predictors.
