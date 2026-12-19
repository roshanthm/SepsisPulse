# SepsisPulse — Phase 5: First LightGBM Model Training Report

## 1. Patient-Level Data Splitting

All `40,336` patients (`1,552,210` hourly rows) were split **strictly by `patient_id`** (70% train / 15% validation / 15% test) using stratified sampling (`seed=42`) on patient-level sepsis status. Zero patients appear in multiple splits.

| Split | Patients | Positive Patients | Negative Patients | Hourly Rows | Positive Rows | Negative Rows |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Train** | 28,235 | 2,052 | 26,183 | 1,086,436 | 19,560 | 1,066,876 |
| **Validation** | 6,050 | 440 | 5,610 | 231,472 | 4,162 | 227,310 |
| **Test (untouched)** | 6,051 | 440 | 5,611 | 234,302 | 4,194 | 230,108 |

- **Excluded from predictors:** `patient_id`, `cohort`, `ICULOS`, `SepsisLabel`
- **Input features:** `131` (40 original clinical/admin measurements + 91... wait: 39 original clinical/admin + 92 engineered = 131 features)

---

## 2. Model Configuration

- **Algorithm:** LightGBM (`lgb.train`, binary classification)
- **Class imbalance handling:** `scale_pos_weight = 54.5438` (computed strictly on training split)
- **Missing values:** Preserved as `NaN` (handled natively by LightGBM)
- **Hyperparameters:** `learning_rate=0.05`, `num_leaves=63`, `min_child_samples=50`, `subsample=0.8`, `colsample_bytree=0.8`, `metric="auc"`, `seed=42`
- **Early stopping:** `50` rounds on validation `auc`; **best iteration = `104`**
- **Training time:** `41.43` seconds

---

## 3. Untouched Test Set Evaluation (Threshold = 0.50)

| Metric | Value |
| :--- | ---: |
| **AUROC** | **0.8180** |
| **AUPRC** | **0.1037** |
| **Recall / Sensitivity** | **0.6853** |
| **Specificity** | **0.7803** |
| **Precision** | **0.0538** |
| **F1-score** | **0.0998** |
| **Brier score** | **0.1387** |

### Confusion Matrix (Hourly Test Rows: 234,302)
- **True Negatives (TN):** `179,559`
- **False Positives (FP):** `50,549`
- **False Negatives (FN):** `1,320`
- **True Positives (TP):** `2,874`

### Calibration Summary
- **Mean predicted probability:** `0.2938` vs. **observed positive rate:** `0.0179` (probability inflation is expected when training with `scale_pos_weight = 54.5438`).
- **5-bin calibration:**
  - Predicted: `[0.0971, 0.2899, 0.4986, 0.6917, 0.8433]`
  - Observed: `[0.0029, 0.0123, 0.0234, 0.0525, 0.1455]`

---

## 4. Row-Level vs. Patient-Level Performance

- **Row-level metrics** evaluate each hourly prediction independently, where positive rows account for only `1.79%` of the test set.
- **Patient-level performance** (whether an episode is flagged at least once, warning lead time before `t_sepsis`, and false alarms per patient-day) cannot be inferred from row-level AUROC/precision alone and requires dedicated episode-level evaluation in a later phase.

---

## 5. Verification & Artifacts

- **Automated tests:** `pytest tests/test_model_training.py -v` — **2 passed in 12.18s** (verifying patient-level split isolation, feature exclusion, model save/reload, `[0, 1]` probability bounds, and exact feature-list match).
- **Saved artifacts:**
  - [`models/sepsispulse_lightgbm.txt`](file:///F:/SepsisPulse/models/sepsispulse_lightgbm.txt)
  - [`models/sepsispulse_lightgbm_metadata.json`](file:///F:/SepsisPulse/models/sepsispulse_lightgbm_metadata.json)
