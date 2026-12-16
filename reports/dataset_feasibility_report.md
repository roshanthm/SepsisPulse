# SepsisPulse – Phase 2: Dataset Feasibility Report

**Dataset:** PhysioNet / Computing in Cardiology Challenge 2019 — *Early Prediction of Sepsis from Clinical Data* (v1.0.0)  
**Source:** https://physionet.org/content/challenge-2019/1.0.0/  
**Local Path:** `F:\SepsisPulse\dataset\raw\challenge-2019-1.0.0\training\`

---

## 1. Dataset Overview

| Metric | Training Set A | Training Set B | Combined |
|---|---:|---:|---:|
| **Patient Files (`.psv`)** | 20,336 | 20,000 | 40,336 |
| **Empty Files** | 0 | 0 | 0 |
| **Total Hourly Records** | 790,215 | 761,995 | 1,552,210 |
| **Columns per File** | 41 | 41 | 41 |
| **Column Order Mismatches** | 0 | 0 | 0 |
| **Duplicate Rows** | 0 | 0 | 0 |
| **Non-Monotonic `ICULOS` Patients** | 0 | 0 | 0 |
| **Non-1-Hour-Step `ICULOS` Patients** | 0 | 0 | 0 |

- **File Format:** Pipe-separated values (`.psv`, delimiter `|`), plain text, one file per patient.
- **Temporal Structure:** Every patient file contains strictly hourly, monotonically increasing `ICULOS` (ICU length of stay in hours, step = 1 hour).
- **Structural Consistency:** Both Training Set A and Training Set B have identical 41-column schemas in the exact same order.

---

## 2. Training Set A Analysis

- **Patient Count:** 20,336
- **Total Hourly Rows:** 790,215
- **Records per Patient (`ICULOS`):** Min = 8, Median = 39.0, Mean = 38.86, Max = 336 hours
- **Demographics:**
  - **Age:** Mean = 62.62, Median = 64.67, Min = 18.11, Max = 89.00 years
  - **Gender:** 58.19% (`1`), 41.81% (`0`)
- **`SepsisLabel` Distribution:**
  - **Positive Hourly Rows (`1`):** 17,136 (2.169%)
  - **Negative Hourly Rows (`0`):** 773,079 (97.831%)
  - **Patients with ≥1 Positive Label:** 1,790 (8.80%)
  - **Patients with No Positive Labels:** 18,546 (91.20%)

---

## 3. Training Set B Analysis

- **Patient Count:** 20,000
- **Total Hourly Rows:** 761,995
- **Records per Patient (`ICULOS`):** Min = 8, Median = 38.0, Mean = 38.10, Max = 336 hours
- **Demographics:**
  - **Age:** Mean = 60.65, Median = 62.00, Min = 14.00, Max = 100.00 years
  - **Gender:** 53.66% (`1`), 46.34% (`0`)
- **`SepsisLabel` Distribution:**
  - **Positive Hourly Rows (`1`):** 10,780 (1.415%)
  - **Negative Hourly Rows (`0`):** 751,215 (98.585%)
  - **Patients with ≥1 Positive Label:** 1,142 (5.71%)
  - **Patients with No Positive Labels:** 18,858 (94.29%)

---

## 4. Complete Clinical Variable Dictionary

All 41 columns present in both datasets are listed below, with observed missing-value percentages:

| # | Variable | Category | Measures & Clinical Meaning | Units | Missing % (Set A) | Missing % (Set B) | Usable for Early Prediction? |
|---|---|---|---|---|---:|---:|---|
| 1 | `HR` | Vital Sign | Heart rate | bpm | 7.74% | 12.10% | Yes |
| 2 | `O2Sat` | Vital Sign | Pulse oximetry oxygen saturation | % | 12.03% | 14.13% | Yes |
| 3 | `Temp` | Vital Sign | Body temperature | °C | 66.22% | 66.10% | Yes (sparse) |
| 4 | `SBP` | Vital Sign | Systolic blood pressure | mm Hg | 15.21% | 13.92% | Yes |
| 5 | `MAP` | Vital Sign | Mean arterial pressure | mm Hg | 10.23% | 14.75% | Yes |
| 6 | `DBP` | Vital Sign | Diastolic blood pressure | mm Hg | 48.13% | 13.94% | Yes (Set A sparser) |
| 7 | `Resp` | Vital Sign | Respiration rate | breaths/min | 9.78% | 21.14% | Yes |
| 8 | `EtCO2` | Vital Sign | End-tidal carbon dioxide | mm Hg | 100.00% | 92.44% | No (100% missing in A) |
| 9 | `BaseExcess` | Lab | Excess bicarbonate / acid-base status | mmol/L | 89.57% | 99.77% | Limited (very sparse in B) |
| 10 | `HCO3` | Lab | Bicarbonate | mmol/L | 91.95% | 99.81% | Limited (very sparse in B) |
| 11 | `FiO2` | Lab | Fraction of inspired oxygen | % / ratio | 85.81% | 97.74% | Limited (sparse in B) |
| 12 | `pH` | Lab | Arterial blood pH | pH | 88.53% | 97.77% | Limited (sparse in B) |
| 13 | `PaCO2` | Lab | Partial pressure of CO2 in arterial blood | mm Hg | 91.23% | 97.77% | Limited (sparse in B) |
| 14 | `SaO2` | Lab | Arterial oxygen saturation | % | 95.04% | 98.11% | Limited (very sparse) |
| 15 | `AST` | Lab | Aspartate transaminase (liver enzyme) | IU/L | 98.50% | 98.25% | Limited (very sparse) |
| 16 | `BUN` | Lab | Blood urea nitrogen (kidney function) | mg/dL | 91.84% | 94.48% | Yes (with carry-forward) |
| 17 | `Alkalinephos` | Lab | Alkaline phosphatase (liver/bone) | IU/L | 98.54% | 98.24% | Limited (very sparse) |
| 18 | `Calcium` | Lab | Serum calcium | mg/dL | 95.02% | 93.17% | Yes (with carry-forward) |
| 19 | `Chloride` | Lab | Serum chloride | mmol/L | 91.68% | 99.38% | Limited (sparse in B) |
| 20 | `Creatinine` | Lab | Serum creatinine (kidney function) | mg/dL | 93.36% | 94.47% | Yes (with carry-forward) |
| 21 | `Bilirubin_direct` | Lab | Direct bilirubin (liver function) | mg/dL | 99.85% | 99.76% | No (>99.7% missing) |
| 22 | `Glucose` | Lab | Serum glucose | mg/dL | 87.77% | 77.84% | Yes (with carry-forward) |
| 23 | `Lactate` | Lab | Lactic acid (tissue hypoperfusion) | mg/dL | 96.57% | 98.12% | Yes (high clinical signal, sparse) |
| 24 | `Magnesium` | Lab | Serum magnesium | mmol/dL | 92.22% | 95.21% | Yes (with carry-forward) |
| 25 | `Phosphate` | Lab | Serum phosphate | mg/dL | 94.95% | 97.06% | Limited (sparse) |
| 26 | `Potassium` | Lab | Serum potassium | mmol/L | 89.14% | 92.30% | Yes (with carry-forward) |
| 27 | `Bilirubin_total` | Lab | Total bilirubin (liver function) | mg/dL | 98.77% | 98.24% | Limited (very sparse) |
| 28 | `TroponinI` | Lab | Cardiac troponin I (myocardial injury) | ng/mL | 99.88% | 98.19% | No (>98% missing) |
| 29 | `Hct` | Lab | Hematocrit | % | 88.22% | 94.18% | Yes (with carry-forward) |
| 30 | `Hgb` | Lab | Hemoglobin | g/dL | 91.16% | 94.12% | Yes (with carry-forward) |
| 31 | `PTT` | Lab | Partial thromboplastin time (coagulation) | seconds | 95.15% | 99.03% | Limited (sparse in B) |
| 32 | `WBC` | Lab | White blood cell count (infection/inflammation) | count×10³/µL | 92.49% | 94.74% | Yes (with carry-forward) |
| 33 | `Fibrinogen` | Lab | Fibrinogen (coagulation) | mg/dL | 99.24% | 99.45% | No (>99% missing) |
| 34 | `Platelets` | Lab | Platelet count (coagulation) | count×10³/µL | 93.48% | 94.66% | Yes (with carry-forward) |
| 35 | `Age` | Demographic | Patient age | years | 0.00% | 0.00% | Yes |
| 36 | `Gender` | Demographic | Patient sex (`0` = Female, `1` = Male) | binary | 0.00% | 0.00% | Yes |
| 37 | `Unit1` | Demographic/ICU | Medical ICU (MICU) indicator | binary | 48.87% | 29.63% | Yes (with missingness flag) |
| 38 | `Unit2` | Demographic/ICU | Surgical ICU (SICU) indicator | binary | 48.87% | 29.63% | Yes (with missingness flag) |
| 39 | `HospAdmTime` | Demographic/ICU | Hours between hospital admit and ICU admit | hours | 0.00% | 0.00% | Yes |
| 40 | `ICULOS` | Demographic/ICU | ICU length of stay | hours | 0.00% | 0.00% | Yes |
| 41 | `SepsisLabel` | Target | Sepsis onset window label (`0` or `1`) | binary | 0.00% | 0.00% | Target variable |

### Unavailable Variables
The dataset does **not** contain:
- Mortality / survival / discharge outcome
- Medication / vasopressor / antibiotic administration
- Fluid balance / urine output
- Mechanical ventilation status (only `FiO2` / `EtCO2` sparsely)
- Free-text clinical notes or ICD diagnosis codes

---

## 5. `SepsisLabel` Explanation

- **`0`**: No sepsis onset within the labeled window at that hour.
- **`1`**: Sepsis onset window. Per the PhysioNet 2019 Challenge definition (Sepsis-3 criteria), `SepsisLabel = 1` is assigned starting **6 hours before** the clinical time of sepsis onset ($t_{\text{sepsis}} - 6$) and continues for all subsequent hours.
- **Observed Counts:**
  - **Training Set A:** 17,136 positive rows (2.169%), 773,079 negative rows; 1,790 positive patients (8.80%), 18,546 negative patients.
  - **Training Set B:** 10,780 positive rows (1.415%), 751,215 negative rows; 1,142 positive patients (5.71%), 18,858 negative patients.
- **Critical Distinction — Predicting `SepsisLabel` vs. True Pre-Onset Prediction:**  
  Because `SepsisLabel = 1` already includes the 6-hour pre-onset window *and* post-onset hours, a model trained to classify `SepsisLabel = 1` at hour $t$ is learning to detect physiological patterns that are *already* occurring in that window. True early prediction requires evaluating **lead time** (how many hours *before* $t_{\text{sepsis}}$ the model crosses an alert threshold) and **not** counting post-onset detections as "early" predictions.

---

## 6. Data Quality and Missingness

- **Vital Signs:** Relatively well-populated (`HR`, `O2Sat`, `SBP`, `MAP`, `Resp` have 7.7%–21.1% missingness), except `Temp` (~66% missing) and `EtCO2` (100% missing in Set A, 92.44% in Set B).
- **Lab Values:** High hourly missingness (typically 85%–99%+) because labs are drawn intermittently (e.g., every 6–24 hours), not every hour.
- **Cross-Hospital Differences:**
  - `DBP` is 48.13% missing in Set A vs. 13.94% in Set B.
  - `EtCO2` is 100% missing in Set A vs. 92.44% in Set B.
  - `HCO3`, `BaseExcess`, `FiO2`, `pH`, `PaCO2`, `Chloride`, `PTT` are noticeably sparser in Set B (>97.7% missing) than Set A (85%–95% missing).
  - Sepsis prevalence is higher in Set A (8.80% of patients) than Set B (5.71% of patients).

---

## 7. SepsisPulse Feature Feasibility Matrix

| Feature | Classification | Justification |
|---|---|---|
| **A. Early Sepsis Risk Prediction** | **POSSIBLE** | 40,336 hourly patient trajectories with `SepsisLabel` directly support time-series/tabular risk modeling. |
| **B. Risk Probability** | **POSSIBLE** | Binary classifiers (e.g., LightGBM/XGBoost/LSTM) output calibrated probabilities $P(\text{SepsisLabel}=1 \mid X_{\le t})$. |
| **C. Risk Trajectory** | **POSSIBLE** | Sequential hourly predictions naturally yield $\Delta p_t = p_t - p_{t-1}$ (increasing, decreasing, stable). |
| **D. Measurement Trends** | **POSSIBLE** | Hourly vitals (`HR`, `MAP`, `SBP`, `O2Sat`, `Resp`, `Temp`) and carried-forward labs support trend visualization. |
| **E. Explainable AI (SHAP)** | **POSSIBLE** | TreeSHAP / KernelSHAP works directly on the 40 input features and engineered temporal features. |
| **F. Clinical Abnormality Indicators** | **POSSIBLE** | Thresholds on `HR`, `SBP`/`MAP`, `Resp`, `Temp`, `Lactate` can flag abnormal measurements. *(Note: These are physiological abnormality flags, not medical diagnoses.)* |
| **G. Organ Dysfunction Indicators** | **PARTIALLY POSSIBLE** | Proxy labs exist (`Creatinine`/`BUN` for kidney, `Bilirubin_total`/`AST` for liver, `PaCO2`/`FiO2`/`O2Sat` for respiratory, `MAP`/`Lactate` for cardiovascular, `Platelets` for coagulation), but high lab missingness (>92–98%) means indicators are only available when labs are drawn. Cannot diagnose organ failure. |
| **H. Patient Replay** | **POSSIBLE** | Strict 1-hour `ICULOS` steps allow exact causal replay using only rows $\le t$. |
| **I. Alert Management** | **PARTIALLY POSSIBLE** | Retrospective alert simulation, false alarm rate, and lead time before $t_{\text{sepsis}}$ can be computed, but requires defining a clinical alert/cooldown policy. |
| **J. Mortality Prediction** | **NOT POSSIBLE** | **No mortality, survival, or discharge outcome column exists** in PhysioNet 2019. |

---

## 8. Dataset Limitations

1. **Severe Class Imbalance:** Only 2.17% (Set A) and 1.42% (Set B) of hourly rows are positive.
2. **High Lab Missingness:** Labs are missing 85%–99.8% of hours; naive imputation without missingness indicators can mislead models.
3. **Cross-Hospital Shift:** Different missingness patterns (`DBP`, `EtCO2`, ABG labs) and sepsis prevalence (8.80% vs. 5.71%) between Set A and Set B.
4. **Potential Data Leakage:** Splitting by *rows* instead of *patient IDs* leaks patient identity; using future hours ($> t$) in normalization or imputation leaks future state.
5. **Missing Clinical Outcomes & Interventions:** No mortality, no antibiotics/vasopressors, no fluid balance—meaning a patient's vitals may stabilize due to unrecorded treatment.

---

## 9. Recommended ML Approach

- **Splitting:** Strict **patient-level** split (e.g., train on Set A, validate/test on Set B for cross-hospital generalization, or grouped k-fold).
- **Causal Feature Engineering:** Forward-fill labs within each patient (no backward-fill), add time-since-last-measurement features, rolling statistics (mean, std, min, max, slope over 6h/12h windows), and missingness indicators.
- **Model:** Gradient Boosted Decision Trees (LightGBM / XGBoost) with `scale_pos_weight` or focal loss, plus probability calibration (isotonic/Platt) and TreeSHAP for per-hour explanations.
- **Evaluation:** Report AUROC, AUPRC, PhysioNet 2019 Utility Score, false alarm rate per patient-day, and median lead time before $t_{\text{sepsis}}$.

---

## 10. Final Project Feasibility Verdict

**Yes — with one explicit scope removal (Mortality Prediction).**  
PhysioNet 2019 Training Sets A and B (40,336 patients, 1,552,210 hourly records) **fully support** building SepsisPulse's core capabilities: Early Sepsis Risk Prediction, Risk Probability, Risk Trajectory, Measurement Trends, SHAP Explainability, Clinical Abnormality Flags, and Causal Patient Replay. **Organ Dysfunction Indicators** and **Alert Management** are **partially possible** (constrained by lab sparsity and retrospective policy assumptions). **Mortality Prediction is NOT possible** with this dataset and must be excluded unless an external dataset (e.g., MIMIC-IV or eICU) is added later.
