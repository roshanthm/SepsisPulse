# SepsisPulse — Phase 2.1: SepsisLabel & Statistics Audit

## 1. Official Label Interpretation

According to the official PhysioNet/Computing in Cardiology Challenge 2019 documentation:
- For sepsis patients, `SepsisLabel = 1` when `t >= t_sepsis - 6` (where `t_sepsis` is the clinical sepsis onset time).
- `SepsisLabel = 0` before `t_sepsis - 6`.
- Once `SepsisLabel` becomes `1`, it remains `1` for all subsequent recorded hours in the patient's ICU stay.
- Non-sepsis patients have `SepsisLabel = 0` for all recorded hours.

Thus, `SepsisLabel = 1` marks the six-hour-ahead prediction window and all subsequent recorded hours for that sepsis episode, not independent sepsis events per row.

---

## 2. Recalculated Patient Statistics

Streaming across all `40,336` `.psv` files (`20,336` in Training Set A, `20,000` in Training Set B):

| Metric | Value |
| :--- | ---: |
| Total patient files | 40,336 |
| Sepsis-positive patients | 2,932 (7.27%) |
| Sepsis-positive patients (Set A) | 1,790 |
| Sepsis-positive patients (Set B) | 1,142 |
| Sepsis-negative patients | 37,404 (92.73%) |

---

## 3. Positive and Negative Hourly Row Counts

| Metric | Count | Percentage |
| :--- | ---: | ---: |
| Total hourly rows | 1,552,210 | 100.00% |
| Positive hourly rows (`SepsisLabel == 1`) | 27,916 | 1.80% |
| Negative hourly rows (`SepsisLabel == 0`) | 1,524,294 | 98.20% |

---

## 4. Positive Rows per Sepsis Patient Distribution

Among the `2,932` sepsis-positive patients:

| Statistic | Value (hours) |
| :--- | ---: |
| Minimum | 1 |
| 25th percentile | 9.0 |
| Median | 10.0 |
| Mean | 9.52 |
| 75th percentile | 10.0 |
| Maximum | 10 |

The maximum of 10 positive rows per patient reflects the Challenge 2019 dataset's truncation of patient records at `t_sepsis + 3` (i.e., `t_sepsis - 6` through `t_sepsis + 3` = 10 hours).

---

## 5. Label Transition Validation

| Transition Check | Patient Count |
| :--- | ---: |
| `1 -> 0` transitions | 0 |
| Multiple `0 -> 1` transitions | 0 |
| Starts at `SepsisLabel == 1` (`ICULOS = 1`) | 426 |

All `2,932` sepsis-positive patients follow a clean, monotonic `0 -> 1` (or `1`-throughout) pattern with zero `1 -> 0` reversals.

---

## 6. Estimated Onset Reference Analysis

Treating `first_pos_iculos + 6` hours as a **derived onset reference** (not an independently observed clinical onset timestamp):

- **First positive `ICULOS`:** Min `1`, Median `29.0`, Mean `50.90`, Max `331`.
- **Last positive `ICULOS`:** Min `8`, Median `38.0`, Mean `59.42`, Max `336`.
- **Record end relative to `first_pos_iculos + 6`:**
  - Ends **before** `first_pos_iculos + 6`: `15` patients
  - Ends **at** `first_pos_iculos + 6`: `4` patients
  - Ends **after** `first_pos_iculos + 6`: `2,913` patients

---

## 7. Explanation of the Six-Hour Prediction Target

- The six-hour shift (`t >= t_sepsis - 6`) means the model is trained to output high risk **up to 6 hours before** the clinical onset reference, as well as during the immediate post-onset window (`t_sepsis` to `t_sepsis + 3`).
- Because `426` patients already have `SepsisLabel = 1` at `ICULOS = 1`, their `t_sepsis` occurred within the first 6 hours of ICU admission (or prior to ICU admission), so `first_pos_iculos + 6` is only an upper-bound reference for those cases.

---

## 8. Data Leakage Prevention Recommendations

1. **Causal feature engineering only:** At any hour `t`, features must be computed exclusively from `ICULOS <= t` (e.g., causal forward-fill, causal rolling windows). Never use backward-fill or full-stay statistics.
2. **Target isolation:** `SepsisLabel` must be used strictly as the prediction target (`y`), never as an input feature or lag feature.
3. **Patient-level splitting:** Train/validation/test splits must be performed by **patient ID**, ensuring all hourly rows from a given patient belong to the same split.
4. **Stratification:** Stratify patient-level splits by sepsis status and cohort (`training_setA` vs. `training_setB`).

---

## 9. Discrepancies with Phase 2 Findings

**None.** All Phase 2 label statistics (`2,932` sepsis-positive patients, `27,916` positive hourly rows, mean `9.52` positive rows per positive patient, and max `10` positive rows per patient) are **100% verified and accurate**.
