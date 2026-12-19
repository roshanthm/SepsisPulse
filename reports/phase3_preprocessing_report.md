# SepsisPulse — Phase 3: Data Preprocessing Report

## 1. Pipeline Overview

The incremental preprocessing pipeline ([`src/data/preprocess.py`](file:///F:/SepsisPulse/src/data/preprocess.py)) streams through all `.psv` files in `training_setA` and `training_setB` one patient at a time without loading all 40,336 patients into memory simultaneously.

- **Raw data protection:** Original `.psv` files were read-only and never modified, renamed, moved, or deleted.
- **Output format choice:** `csv.gz` (`sepsis_processed.csv.gz`) was chosen because `pyarrow` was not installed and its PyPI download timed out; `csv.gz` requires zero extra dependencies, preserves `NaN` vs. `0.0` explicitly, and supports incremental streaming writes.
- **Idempotency:** Each run overwrites the output files cleanly, preventing duplicate records on repeated runs.

---

## 2. Processed Dataset & Manifest Outputs

- [`dataset/processed/sepsis_processed.csv.gz`](file:///F:/SepsisPulse/dataset/processed/sepsis_processed.csv.gz) — Full processed dataset with `patient_id` and `cohort` (`A`/`B`) prepended, preserving all 41 original columns, `ICULOS` chronology, `SepsisLabel`, and `NaN` values.
- [`dataset/processed/patient_manifest.csv`](file:///F:/SepsisPulse/dataset/processed/patient_manifest.csv) — Patient-level manifest containing `patient_id`, `cohort`, `row_count`, `missing_cells`, `missing_pct`, `sepsis_positive`, `pos_row_count`, `neg_row_count`, `first_pos_iculos`, `last_pos_iculos`, chronology checks, and quality flags.
- [`dataset/processed/preprocessing_summary.json`](file:///F:/SepsisPulse/dataset/processed/preprocessing_summary.json) — Machine-readable summary of the run.

---

## 3. Reconciliation & Quality Flag Summary

| Metric | Value |
| :--- | ---: |
| Total patients processed | 40,336 |
| Training Set A patients | 20,336 |
| Training Set B patients | 20,000 |
| Total hourly rows | 1,552,210 |
| Positive hourly rows (`SepsisLabel == 1`) | 27,916 |
| Negative hourly rows (`SepsisLabel == 0`) | 1,524,294 |
| Sepsis-positive patients | 2,932 |
| Flag: starts at `SepsisLabel == 1` | 426 |
| Flag: ends before `first_pos_iculos + 6` | 15 |
| Flag: ends at `first_pos_iculos + 6` | 4 |
| Non-monotonic `ICULOS` patients | 0 |
| Duplicate `ICULOS` patients | 0 |
| Gap `ICULOS` patients | 0 |

---

## 4. Verification

Automated tests in [`tests/test_preprocessing.py`](file:///F:/SepsisPulse/tests/test_preprocessing.py) verify:
- Explicit preservation of `NaN` vs. `0.0`
- Correct quality flag assignment
- Idempotency across repeated runs
- Exact reconciliation of all `40,336` patients and `1,552,210` rows
