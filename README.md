# SepsisPulse

**SepsisPulse** is an AI-powered ICU patient monitoring and early sepsis risk-estimation research platform built on the PhysioNet/Computing in Cardiology Challenge 2019 dataset.

---

## Objectives

- Estimate hourly sepsis risk from physiological time-series measurements using strictly causal features.
- Evaluate early-warning performance beyond row-level classification (warning-window sensitivity, lead time, and false alarms per patient-day).
- Support future explainable clinical decision-support research (SHAP) and chronological patient replay.

## Main Capabilities (Current)

- **Incremental Preprocessing:** Streams `40,336` `.psv` patient stays (`1,552,210` hourly rows), preserving `NaN` values, `ICULOS` chronology, and `SepsisLabel` integrity.
- **Causal Time-Series Feature Engineering:** Generates `92` leakage-free features (`131` total predictors) capturing rolling baselines (`3h`/`6h`/`12h`), short-term trends, missingness indicators, and observation staleness.
- **Patient-Level LightGBM Baseline:** Trained with patient-stratified splitting (`70/15/15`), class-imbalance weighting (`scale_pos_weight`), and validation-AUC early stopping (`AUROC 0.8180` on untouched test set).
- **Early-Warning & Warning-Window Evaluation:** Measures patient-level detection, `6h`/`12h`/`24h`/`48h` pre-onset window sensitivity, and false-alarm episodes per patient-day with cooldown grouping.

## System Architecture

See [`docs/architecture.md`](docs/architecture.md) and [`docs/methodology.md`](docs/methodology.md) for detailed pipeline diagrams and methodology.

## Technology Stack

- **ML & Data:** Python, Pandas, NumPy, LightGBM, Scikit-learn
- **Testing & CI:** Pytest, GitHub Actions
- **Planned:** SHAP (explainability), FastAPI (backend), React + TypeScript (frontend), SQLite/PostgreSQL

## Repository Structure

```text
SepsisPulse/
├── .github/workflows/        # CI workflow (pytest)
├── docs/                     # Architecture and methodology documentation
├── models/                   # Saved LightGBM model and metadata
├── reports/                  # Phase 2–6.1 exploration, audit, and evaluation reports
├── src/
│   ├── data/                 # Incremental preprocessing pipeline
│   ├── features/             # Causal time-series feature engineering
│   ├── models/               # LightGBM training and evaluation
│   ├── evaluation/           # Patient-level, lead-time, and warning-window evaluation
│   └── explainability/       # Planned (SHAP)
├── tests/                    # Automated unit and reconciliation tests
├── .gitignore
├── README.md
└── requirements.txt
```

## Dataset & Limitations

- **Dataset:** PhysioNet 2019 Sepsis Prediction Challenge (`training_setA`: `20,336` patients; `training_setB`: `20,000` patients). Raw and processed datasets are excluded from Git via `.gitignore`.
- **Limitations:** ICU-only population; high hourly lab missingness (>82%–99%); `first_pos_iculos + 6` is a challenge-derived onset reference rather than an independently verified clinical timestamp; predicted probabilities are uncalibrated due to `scale_pos_weight`. **Not clinically validated.**

## Current Development Status

- **Phases 1–6.1 Complete:** Environment setup, dataset exploration & label audit, incremental preprocessing, causal feature engineering, LightGBM baseline training, and early-warning/warning-window evaluation.
- **Planned (Phase 7+):** SHAP explainability, FastAPI backend, and React + TypeScript frontend.

## Setup Instructions

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v -k "not reconciliation"
```
