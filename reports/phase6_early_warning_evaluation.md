# SepsisPulse — Phase 6: Early-Warning Performance Evaluation Report

## 1. Overview

This report evaluates the Phase 5 LightGBM model ([`models/sepsispulse_lightgbm.txt`](file:///F:/SepsisPulse/models/sepsispulse_lightgbm.txt)) at the **patient and sepsis-episode level** using [`src/evaluation/early_warning_evaluation.py`](file:///F:/SepsisPulse/src/evaluation/early_warning_evaluation.py). No model retraining, split changes, or test-set threshold tuning were performed.

- **Validation split:** `6,050` patients (`440` sepsis-positive, `5,610` sepsis-negative; `8,622.46` negative patient-days)
- **Untouched Test split:** `6,051` patients (`440` sepsis-positive, `5,611` sepsis-negative; `8,623.04` negative patient-days; `234,302` hourly rows)

---

## 2. Threshold Analysis (Validation → Untouched Test)

Exploratory thresholds (`0.10`, `0.20`, `0.30`, `0.50`, `0.70`) were evaluated on **validation** data first to examine the trade-off between patient-level sensitivity and false alarms per patient-day, then evaluated on the **untouched test** set.

### Validation Set Results
| Threshold | Patient Sensitivity | Detected / Missed Pos | Pre-Onset Alerts (of 364 eligible) | Median Lead Time (h) | Neg Patients w/ FP | FP Episodes / Patient-Day |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.10 | 1.0000 | 440 / 0 | 364 | 37.0 | 5,556 | 1.4858 |
| 0.20 | 0.9955 | 438 / 2 | 360 | 36.0 | 4,932 | 1.3683 |
| 0.30 | 0.9818 | 432 / 8 | 354 | 36.0 | 4,288 | 1.1329 |
| 0.50 | 0.9159 | 403 / 37 | 332 | 32.5 | 2,775 | 0.7744 |
| 0.70 | 0.7136 | 314 / 126 | 264 | 30.0 | 1,177 | 0.3131 |

### Untouched Test Set Results
| Threshold | Patient Sensitivity | Detected / Missed Pos | Pre-Onset Alerts (of 378 eligible) | At/After Onset | Eligible Missed | Median Lead Time (h) | Neg Patients w/ FP | FP Episodes / Patient-Day |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.10 | 1.0000 | 440 / 0 | 377 | 1 | 0 | 49.0 | 5,573 | 1.5076 |
| 0.20 | 0.9932 | 437 / 3 | 376 | 1 | 1 | 48.0 | 4,954 | 1.3582 |
| 0.30 | 0.9841 | 433 / 7 | 373 | 1 | 4 | 48.0 | 4,307 | 1.1605 |
| 0.50 | 0.9250 | 407 / 33 | 344 | 12 | 22 | 48.0 | 2,769 | 0.7516 |
| 0.70 | 0.7455 | 328 / 112 | 275 | 19 | 84 | 42.0 | 1,189 | 0.3109 |

---

## 3. Early-Warning Lead-Time Analysis (Test Set, Threshold = 0.50)

- **Estimated onset reference:** `first_positive_ICULOS + 6` (challenge-derived reference, **not** an independently verified clinical onset timestamp).
- **Excluded from pre-onset lead-time:** `62` test patients whose `SepsisLabel = 1` at `ICULOS = 1`.
- **Eligible positive patients:** `378`
  - **Alerts before estimated onset reference:** `344` (`91.01%` of eligible)
  - **Alerts at or after estimated onset reference:** `12` (`3.17%`)
  - **Missed:** `22` (`5.82%`)
- **Lead-time distribution among pre-onset alerts:** Median `48.0` hours, Mean `64.78` hours (IQR: `17.0`–`94.25` hours).

---

## 4. False Alarms per Patient-Day & Alert Grouping

Consecutive positive hourly predictions (`prob >= threshold`) are grouped into a single alert episode so that a sustained high-risk period counts as one alert rather than many.
- **At threshold `0.50` (no cooldown):** `36,924` false-positive hours across `2,769` negative test patients group into `6,481` alert episodes (**`0.7516` false-alarm episodes per patient-day**).
- **With a 6-hour cooldown (`cooldown_hours=6`):** `6,481` episodes consolidate into `3,869` episodes (**`0.4487` false-alarm episodes per patient-day**, a `40.3%` reduction) with identical patient sensitivity (`0.9250`).

---

## 5. Calibration Analysis (Untouched Test Set)

- **Brier score:** `0.1387`
- **Mean predicted probability:** `0.2938` vs. **observed positive rate:** `0.0179`
- **10-bin calibration:**
  - Predicted: `[0.0575, 0.1449, 0.2463, 0.3486, 0.4499, 0.5490, 0.6490, 0.7461, 0.8382, 0.9139]`
  - Observed: `[0.0017, 0.0043, 0.0104, 0.0149, 0.0207, 0.0262, 0.0396, 0.0689, 0.1320, 0.3308]`
- **Effect of `scale_pos_weight = 54.5438`:** Training with `scale_pos_weight` shifts predicted probabilities upward (improving sensitivity/ranking) at the cost of systematic over-prediction of absolute risk. Risk scores should be interpreted as relative risk rankings rather than calibrated clinical probabilities.

---

## 6. Verification & Limitations

- **Synthetic tests:** `pytest tests/test_early_warning_evaluation.py -v` — **2 passed in 3.61s**.
- **Limitations:** Estimated onset reference is challenge-derived (`first_pos_iculos + 6`); long median lead times (`48h`) reflect that elevated risk scores also trigger early in stays with `0.50` threshold, contributing to `0.7516` FP episodes/patient-day without cooldown.
