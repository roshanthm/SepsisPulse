# SepsisPulse — Phase 7: SHAP Explainability Report

## 1. Overview & Sampling

SHAP `TreeExplainer` was applied to the existing Phase 5 LightGBM model ([`models/sepsispulse_lightgbm.txt`](file:///F:/SepsisPulse/models/sepsispulse_lightgbm.txt)) using [`src/explainability/shap_explainer.py`](file:///F:/SepsisPulse/src/explainability/shap_explainer.py).

- **Sample:** Reproducible stratified sample (`seed=42`) of `2,000` untouched test-set hourly rows (`500` `SepsisLabel=1`, `1,500` `SepsisLabel=0`).
- **Features:** Exact `131` model features in training order (`patient_id`, `cohort`, `ICULOS`, `SepsisLabel` excluded).
- **Additivity:** Verified `base_value + sum(shap_values) == raw_margin` within `1e-3` (`base_value_margin = -1.2053`).
- **Important Note:** SHAP explains *model behaviour* (which features drive raw, uncalibrated LightGBM scores), **not** medical causation.

---

## 2. Global Feature Importance

### Category-Level Importance (Sum of Mean |SHAP|)
| Category | Total Mean \|SHAP\| |
| :--- | ---: |
| Vital Trends & Rolling | 1.4781 |
| Missingness & Staleness | 1.1674 |
| Demographics & Admin | 0.6240 |
| Current Vitals | 0.1148 |
| Current Labs | 0.0422 |

### Top 20 Most Influential Features
| Rank | Feature | Mean \|SHAP\| | Mean SHAP | Category |
| ---: | :--- | ---: | ---: | :--- |
| 1 | `FiO2_hours_since_obs` | 0.4185 | +0.0476 | Missingness & Staleness |
| 2 | `HospAdmTime` | 0.2834 | +0.0424 | Demographics & Admin |
| 3 | `Bilirubin_total_hours_since_obs` | 0.2663 | +0.0587 | Missingness & Staleness |
| 4 | `Unit1` | 0.2159 | +0.0155 | Demographics & Admin |
| 5 | `Lactate_hours_since_obs` | 0.2120 | +0.0196 | Missingness & Staleness |
| 6 | `Resp_roll12_mean` | 0.1511 | +0.0172 | Vital Trends & Rolling |
| 7 | `Temp_roll6_max` | 0.1359 | +0.0169 | Vital Trends & Rolling |
| 8 | `SBP_roll12_mean` | 0.0864 | +0.0123 | Vital Trends & Rolling |
| 9 | `HR_roll3_mean` | 0.0843 | +0.0115 | Vital Trends & Rolling |
| 10 | `Temp_roll12_mean` | 0.0779 | +0.0196 | Vital Trends & Rolling |
| 11 | `HR_roll6_max` | 0.0772 | +0.0072 | Vital Trends & Rolling |
| 12 | `pH_hours_since_obs` | 0.0767 | +0.0174 | Missingness & Staleness |
| 13 | `Age` | 0.0696 | +0.0022 | Demographics & Admin |
| 14 | `MAP_roll6_min` | 0.0685 | -0.0061 | Vital Trends & Rolling |
| 15 | `EtCO2` | 0.0589 | +0.0106 | Current Vitals |
| 16 | `Hgb_hours_since_obs` | 0.0567 | +0.0027 | Missingness & Staleness |
| 17 | `O2Sat_roll6_min` | 0.0516 | +0.0067 | Vital Trends & Rolling |
| 18 | `O2Sat_roll12_mean` | 0.0481 | +0.0096 | Vital Trends & Rolling |
| 19 | `SBP_roll6_min` | 0.0453 | -0.0009 | Vital Trends & Rolling |
| 20 | `Temp_roll3_mean` | 0.0423 | +0.0102 | Vital Trends & Rolling |

### Plots
- [`reports/figures/shap_summary_beeswarm.png`](file:///F:/SepsisPulse/reports/figures/shap_summary_beeswarm.png)
- [`reports/figures/shap_feature_importance.png`](file:///F:/SepsisPulse/reports/figures/shap_feature_importance.png)

---

## 3. Individual Anonymised Examples

### Higher-Risk Example (`HighRisk_Example`, `ICULOS = 139`, `SepsisLabel = 1`)
- **Raw model score:** `0.9242` (uncalibrated; raw margin `+2.5007` vs. base `-1.2053`)
- **Top 5 contributors:**
  - `FiO2_hours_since_obs = 61.0` → `+1.1441` (increases risk)
  - `Lactate_hours_since_obs = 124.0` → `+0.9674` (increases risk)
  - `DBP_hours_since_obs = 60.0` → `+0.2102` (increases risk)
  - `SBP_roll12_mean = NaN` → `+0.1906` (increases risk)
  - `HR_roll6_max = NaN` → `+0.1464` (increases risk)

### Lower-Risk Example (`LowRisk_Example`, `ICULOS = 20`, `SepsisLabel = 0`)
- **Raw model score:** `0.0134` (uncalibrated; raw margin `-4.3023` vs. base `-1.2053`)
- **Top 5 contributors:**
  - `HospAdmTime = -4.11` → `-0.6926` (decreases risk)
  - `FiO2_hours_since_obs = NaN` → `-0.3485` (decreases risk)
  - `Lactate_hours_since_obs = NaN` → `-0.2100` (decreases risk)
  - `MAP_roll6_min = 118.0` → `-0.1910` (decreases risk)
  - `MAP_roll12_mean = 129.5` → `-0.1684` (decreases risk)

---

## 4. Verification & Limitations

- `pytest tests/test_shap_explainer.py -v`: **1 passed in 7.91s** (verifying SHAP dimensions, feature order, additivity, and reproducibility).
- **Limitations:** Global SHAP relies heavily on `_hours_since_obs` and `HospAdmTime` (reflecting clinical ordering/ICU-stay patterns rather than direct physiological causation); raw scores are uncalibrated.
