# SepsisPulse — Phase 4: Time-Series Feature Engineering Report

## 1. Pipeline Overview

[`src/features/feature_engineering.py`](file:///F:/SepsisPulse/src/features/feature_engineering.py) streams [`dataset/processed/sepsis_processed.csv.gz`](file:///F:/SepsisPulse/dataset/processed/sepsis_processed.csv.gz) in chunks (50,000 rows), buffers any patient spanning a chunk boundary, and computes strictly causal, patient-isolated time-series features into [`dataset/processed/sepsis_features.csv.gz`](file:///F:/SepsisPulse/dataset/processed/sepsis_features.csv.gz).

---

## 2. Output Dimensions & Performance

| Metric | Value |
| :--- | ---: |
| Total patients | 40,336 |
| Total hourly rows | 1,552,210 |
| Original columns preserved | 43 (`patient_id`, `cohort`, 40 clinical/admin, `SepsisLabel`) |
| Engineered features added | 92 |
| Total output columns | 135 |
| Processing time | 4,588.24 s (~76.5 min) |

---

## 3. Engineered Features & Clinical Interpretation

### A. Core Vital Signs (`HR`, `O2Sat`, `Temp`, `SBP`, `MAP`, `DBP`, `Resp` — 7 vitals × 10 features = 70 features)

| Feature Suffix | Calculation (Causal, `ICULOS <= t`) | Clinical Interpretation |
| :--- | :--- | :--- |
| `_prev1` | `s.shift(1)` | Immediate prior hour's vital sign value. |
| `_diff1` | `s - s.shift(1)` | 1-hour rate of change (acute spikes or drops). |
| `_roll3_mean` | `s.rolling(3, min_periods=1).mean()` | Short-term 3-hour baseline. |
| `_roll6_mean` | `s.rolling(6, min_periods=1).mean()` | Medium-term 6-hour baseline. |
| `_roll12_mean` | `s.rolling(12, min_periods=1).mean()` | Extended 12-hour baseline. |
| `_roll6_min` | `s.rolling(6, min_periods=1).min()` | 6-hour minimum (e.g., hypotension or hypothermia nadir). |
| `_roll6_max` | `s.rolling(6, min_periods=1).max()` | 6-hour maximum (e.g., fever or tachycardia peak). |
| `_trend6` | `s - _roll6_mean` | Deviation of current hour from 6-hour baseline (acute deterioration/recovery). |
| `_isna` | `s.isna().astype(int8)` | Explicit missingness indicator at hour `t`. |
| `_hours_since_obs` | Hours since last non-NaN observation (`NaN` until first obs) | Captures monitoring frequency and staleness. |

### B. Key Laboratory Measurements (`WBC`, `Lactate`, `Creatinine`, `Bilirubin_total`, `Platelets`, `Glucose`, `BUN`, `Potassium`, `Hgb`, `pH`, `FiO2` — 11 labs × 2 features = 22 features)

| Feature Suffix | Calculation | Clinical Interpretation |
| :--- | :--- | :--- |
| `_isna` | `s.isna().astype(int8)` | Whether the lab was ordered/recorded at hour `t`. |
| `_hours_since_obs` | Hours since last non-NaN lab result (`NaN` until first obs) | Captures how recent the last lab result is without forward-filling. |

*Note: Laboratory values are **not** forward-filled; raw `NaN` values are preserved so tree-based models (e.g., LightGBM) can handle missingness natively alongside `_isna` and `_hours_since_obs`.*

---

## 4. Leakage Prevention & Verification

- **No future leakage:** All rolling windows, shifts, and `hours_since_obs` use only `ICULOS <= t`.
- **Patient isolation:** Each patient's time series is processed independently; chunk boundaries buffer split patients.
- **Target & ID isolation:** `SepsisLabel`, `patient_id`, `cohort`, and `ICULOS` are preserved for grouping/target/chronology and never used as predictive features.
- **Automated tests:** `pytest tests/test_feature_engineering.py -v` — **3 passed in 3.60s**, verifying rolling math, patient isolation, no future leakage, `SepsisLabel` isolation, and idempotency.

---

## 5. Limitations

- First-hour rows (`ICULOS = 1`) naturally have `NaN` for `_prev1` and `_diff1`.
- Labs remain sparse (>82%–99% missing at the hourly level) because they are not forward-filled.
