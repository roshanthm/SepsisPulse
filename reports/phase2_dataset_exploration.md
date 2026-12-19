# SepsisPulse — Phase 2: Dataset Verification & Exploration Report

## 1. Dataset Overview

The local PhysioNet/Computing in Cardiology Challenge 2019 dataset is stored in `F:\SepsisPulse\dataset\raw\challenge-2019-1.0.0\training\`, organized into two hospital cohorts:
- `training_setA/`
- `training_setB/`

(`F:\SepsisPulse\dataset\raw\physionet_2019` is currently empty with 0 files.)

- **Format:** Pipe-separated values (`.psv`), one file per ICU patient stay.
- **Row granularity:** Each row represents 1 hour of ICU observations (`ICULOS`).
- **Total patient files:** `40,336`
- **Total hourly records:** `1,552,210`
- **File integrity:** `0` corrupted/unreadable files; `0` duplicate filenames between Training Set A and Training Set B.

---

## 2. Training Set A and B Statistics

| Metric | Training Set A | Training Set B | Total |
| :--- | ---: | ---: | ---: |
| Patient `.psv` files | 20,336 | 20,000 | 40,336 |
| Hourly records (rows) | 790,215 | 761,995 | 1,552,210 |
| Sepsis-positive patients | 1,790 | 1,142 | 2,932 |
| Sepsis-positive patient rate | 8.80% | 5.71% | 7.27% |

---

## 3. Available Columns and Explanations

Each `.psv` file contains **41 columns** (`float64` for clinical/demographic measurements, `int64` for `Gender`, `ICULOS`, and `SepsisLabel`):

- **Vital Signs (8):** `HR` (Heart Rate, bpm), `O2Sat` (Pulse oximetry, %), `Temp` (Temperature, °C), `SBP` (Systolic BP, mm Hg), `MAP` (Mean Arterial Pressure, mm Hg), `DBP` (Diastolic BP, mm Hg), `Resp` (Respiration rate, breaths/min), `EtCO2` (End-tidal CO2, mm Hg).
- **Laboratory Values (26):** `BaseExcess`, `HCO3`, `FiO2`, `pH`, `PaCO2`, `SaO2`, `AST`, `BUN`, `Alkalinephos`, `Calcium`, `Chloride`, `Creatinine`, `Bilirubin_direct`, `Glucose`, `Lactate`, `Magnesium`, `Phosphate`, `Potassium`, `Bilirubin_total`, `TroponinI`, `Hct`, `Hgb`, `PTT`, `WBC`, `Fibrinogen`, `Platelets`.
- **Demographics & Administrative (6):** `Age` (years), `Gender` (0/1), `Unit1` (MICU indicator), `Unit2` (SICU indicator), `HospAdmTime` (hours between hospital and ICU admission), `ICULOS` (ICU length-of-stay in hours, 1-indexed).
- **Target Label (1):** `SepsisLabel` (`1` for sepsis-positive hours, `0` otherwise).

---

## 4. Missing-Value Analysis

Across all `1,552,210` hourly rows and `40,336` patients:

| Column | Dtype | Available Obs | Missing Count | Missing % | Patients w/ Missing |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `HR` | float64 | 1,398,811 | 153,399 | 9.88% | 35,667 (88.42%) |
| `MAP` | float64 | 1,358,940 | 193,270 | 12.45% | 36,492 (90.47%) |
| `O2Sat` | float64 | 1,349,474 | 202,736 | 13.06% | 36,792 (91.21%) |
| `SBP` | float64 | 1,325,945 | 226,265 | 14.58% | 37,102 (91.98%) |
| `Resp` | float64 | 1,313,875 | 238,335 | 15.35% | 36,427 (90.31%) |
| `DBP` | float64 | 1,065,656 | 486,554 | 31.35% | 38,046 (94.32%) |
| `Temp` | float64 | 525,226 | 1,026,984 | 66.16% | 39,852 (98.80%) |
| `Glucose` | float64 | 265,516 | 1,286,694 | 82.89% | 40,336 (100.00%) |
| `Potassium` | float64 | 144,525 | 1,407,685 | 90.69% | 40,336 (100.00%) |
| `Hct` | float64 | 137,433 | 1,414,777 | 91.15% | 40,336 (100.00%) |
| `FiO2` | float64 | 129,365 | 1,422,845 | 91.67% | 40,334 (100.00%) |
| `Hgb` | float64 | 114,591 | 1,437,619 | 92.62% | 40,336 (100.00%) |
| `pH` | float64 | 107,573 | 1,444,637 | 93.07% | 40,335 (100.00%) |
| `BUN` | float64 | 106,568 | 1,445,642 | 93.13% | 40,336 (100.00%) |
| `WBC` | float64 | 99,447 | 1,452,763 | 93.59% | 40,336 (100.00%) |
| `Magnesium` | float64 | 97,951 | 1,454,259 | 93.69% | 40,336 (100.00%) |
| `Creatinine` | float64 | 94,616 | 1,457,594 | 93.90% | 40,336 (100.00%) |
| `Platelets` | float64 | 92,209 | 1,460,001 | 94.06% | 40,336 (100.00%) |
| `Calcium` | float64 | 91,331 | 1,460,879 | 94.12% | 40,336 (100.00%) |
| `PaCO2` | float64 | 86,301 | 1,465,909 | 94.44% | 40,336 (100.00%) |
| `BaseExcess` | float64 | 84,145 | 1,468,065 | 94.58% | 40,335 (100.00%) |
| `Chloride` | float64 | 70,466 | 1,481,744 | 95.46% | 40,336 (100.00%) |
| `HCO3` | float64 | 65,028 | 1,487,182 | 95.81% | 40,336 (100.00%) |
| `Phosphate` | float64 | 62,301 | 1,489,909 | 95.99% | 40,336 (100.00%) |
| `EtCO2` | float64 | 57,636 | 1,494,574 | 96.29% | 40,325 (99.97%) |
| `SaO2` | float64 | 53,561 | 1,498,649 | 96.55% | 40,336 (100.00%) |
| `PTT` | float64 | 45,699 | 1,506,511 | 97.06% | 40,336 (100.00%) |
| `Lactate` | float64 | 41,446 | 1,510,764 | 97.33% | 40,336 (100.00%) |
| `AST` | float64 | 25,183 | 1,527,027 | 98.38% | 40,336 (100.00%) |
| `Alkalinephos` | float64 | 24,941 | 1,527,269 | 98.39% | 40,336 (100.00%) |
| `Bilirubin_total` | float64 | 23,141 | 1,529,069 | 98.51% | 40,336 (100.00%) |
| `TroponinI` | float64 | 14,781 | 1,537,429 | 99.05% | 40,336 (100.00%) |
| `Fibrinogen` | float64 | 10,242 | 1,541,968 | 99.34% | 40,336 (100.00%) |
| `Bilirubin_direct` | float64 | 2,990 | 1,549,220 | 99.81% | 40,336 (100.00%) |
| `Unit1` / `Unit2` | float64 | 940,250 | 611,960 | 39.43% | 15,617 (38.72%) |
| `HospAdmTime` | float64 | 1,552,202 | 8 | 0.00% | 1 (0.00%) |
| `Age`, `Gender`, `ICULOS`, `SepsisLabel` | float64/int64 | 1,552,210 | 0 | 0.00% | 0 (0.00%) |

**Key takeaway:** Core vital signs (`HR`, `MAP`, `O2Sat`, `SBP`, `Resp`) are available in 84.6%–90.1% of hourly rows. Laboratory values are recorded sparsely (typically >90% missingness at the hourly level), reflecting real-world clinical ordering rather than data corruption.

---

## 5. Sepsis Label Distribution

- **Sepsis-positive patients:** `2,932` (`7.27%`)
- **Sepsis-negative patients:** `37,404` (`92.73%`)
- **Total positive hourly records (`SepsisLabel == 1`):** `27,916` (`1.80%` of all rows)
- **Total negative hourly records (`SepsisLabel == 0`):** `1,524,294` (`98.20%` of all rows)
- **Positive hourly records per positive patient:** Min `1`, Median `10.0`, Mean `9.52`, Max `10`.
- **First positive `ICULOS` among positive patients:** Min `1`, 25th percentile `7.0`, Median `29.0`, Mean `50.90`, 75th percentile `73.0`, Max `331`.

**Six-hour pre-onset labelling window:** In the PhysioNet 2019 Challenge, `SepsisLabel = 1` is assigned starting 6 hours before the clinical sepsis onset time (`t_sepsis - 6`) and continues through `t_sepsis + 3` (up to 10 consecutive hours, or truncated by ICU discharge/admission). Therefore, multiple `SepsisLabel = 1` rows within a single patient file represent the same sepsis episode, not separate sepsis cases.

---

## 6. Patient Timeline Analysis

- **Record lengths (hours per patient):**
  - Min: `8` hours
  - 25th percentile: `24.0` hours
  - Median: `38.0` hours
  - Mean: `38.48` hours
  - 75th percentile: `47.0` hours
  - 90th percentile: `55.0` hours
  - 99th percentile: `133.0` hours
  - Max: `336` hours
- **Chronological integrity:**
  - Non-monotonic `ICULOS` patients: `0`
  - Duplicate `ICULOS` patients: `0`
  - Gap `ICULOS` patients (`diff > 1`): `0`

**Conclusion:** `ICULOS` progresses strictly by +1 hour in every single patient file. **Chronological patient replay is 100% feasible** without timestamp sorting or gap repair.

---

## 7. Clinical Measurement Feasibility

| Measurement | Missing % | Availability Tier | Supported SepsisPulse Role |
| :--- | ---: | :--- | :--- |
| `HR` | 9.88% | High | Vital-sign monitoring, abnormality indicators, risk prediction, trend analysis |
| `MAP` | 12.45% | High | Vital-sign monitoring, abnormality indicators, risk prediction, trend analysis |
| `O2Sat` | 13.06% | High | Vital-sign monitoring, abnormality indicators, risk prediction, trend analysis |
| `SBP` | 14.58% | High | Vital-sign monitoring, abnormality indicators, risk prediction, trend analysis |
| `Resp` | 15.35% | High | Vital-sign monitoring, abnormality indicators, risk prediction, trend analysis |
| `DBP` | 31.35% | Moderate | Vital-sign monitoring, risk prediction, trend analysis |
| `Temp` | 66.16% | Moderate-Low | Abnormality indicators, risk prediction (with forward-fill/missingness flags) |
| `Glucose` | 82.89% | Low (Lab) | Risk prediction, periodic/trend context |
| `WBC` | 93.59% | Sparse (Lab) | Risk prediction, physiological abnormality indicators |
| `Creatinine` | 93.90% | Sparse (Lab) | Risk prediction, organ-function context |
| `Platelets` | 94.06% | Sparse (Lab) | Risk prediction, organ-function context |
| `EtCO2` | 96.29% | Very Sparse | Optional risk prediction feature (mostly ventilated patients) |
| `Lactate` | 97.33% | Very Sparse (Lab) | High-value risk prediction indicator when present |
| `Bilirubin_total` | 98.51% | Very Sparse (Lab) | Risk prediction, organ-function context |

*Note: These measurements support risk estimation and physiological monitoring research; none independently diagnose sepsis or other diseases.*

---

## 8. Data Quality Issues

1. **Severe lab missingness:** 26 lab columns have 82.9%–99.8% missingness at the hourly level.
2. **Cohort imbalance:** Training Set A has an 8.80% sepsis-positive patient rate vs. 5.71% in Training Set B.
3. **Class imbalance at hourly level:** Only 1.80% of all hourly rows are `SepsisLabel == 1`.
4. **Minor metadata missingness:** `Unit1`/`Unit2` are missing in 39.43% of rows; `HospAdmTime` is missing in 8 rows (1 patient).

---

## 9. Limitations

- **ICU-only population:** The dataset represents ICU stays, so periodic outpatient check-up workflows cannot be directly validated on this dataset alone.
- **No raw timestamps or clinical notes:** Only relative ICU hours (`ICULOS`) and structured vitals/labs are provided.
- **Truncated windows:** Some patients have short stays (min 8 hours) or `SepsisLabel = 1` starting at `ICULOS = 1`.

---

## 10. Recommendations for Phase 3

1. **Patient-level stratified splitting:** Split train/validation/test by patient ID (never by row) stratified by sepsis status and cohort (A/B) to prevent data leakage.
2. **Causal imputation & missingness features:** Use forward-fill within each patient timeline (never backward-fill) combined with missingness indicators and time-since-last-measurement features.
3. **Rolling temporal features:** Compute causal rolling statistics (mean, std, min, max, delta) over 3h, 6h, and 12h windows on core vitals (`HR`, `MAP`, `O2Sat`, `SBP`, `Resp`, `Temp`).
4. **Tree-based baseline (LightGBM):** Leverage LightGBM's native handling of `NaN` values for sparse lab features alongside engineered vital-sign trends.
