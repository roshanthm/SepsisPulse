# SepsisPulse

An AI-powered patient monitoring and early-warning research platform built on the PhysioNet 2019 Sepsis Prediction Challenge dataset (~40,336 ICU patient records across Training Set A and B).

## Main Objectives

- Develop and evaluate early sepsis risk prediction models using clinical time-series data.
- Provide explainable risk insights (SHAP) to support clinical decision-making research.
- Support both frequent (ICU/hospitalized) and periodic (general check-up) monitoring workflows.

## Monitoring Scenarios

- **Frequent Monitoring:** Hospitalized and ICU patients, using frequently recorded measurements to estimate sepsis risk.
- **Periodic Monitoring:** General patients who visit hospitals for regular check-ups, allowing historical measurements to be compared across visits.

## Technology Stack

- **ML & Data:** Python, Pandas, NumPy, LightGBM, Scikit-learn, SHAP
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Frontend:** React + TypeScript *(planned)*
- **Database:** SQLite initially, with PostgreSQL as a possible later option *(planned)*

## Project Structure

```text
SepsisPulse/
├── dataset/
│   ├── raw/                  # PhysioNet 2019 data (excluded from Git)
│   └── processed/            # Processed datasets (excluded from Git)
├── notebooks/                # Exploratory analysis and experiments
├── src/
│   ├── data/                 # Data loading and ingestion
│   ├── features/             # Feature engineering
│   ├── models/               # Model training and inference
│   ├── evaluation/           # Metrics and validation
│   └── explainability/       # SHAP and interpretability
├── backend/                  # FastAPI backend (planned)
├── frontend/                 # React + TypeScript frontend (planned)
├── models/                   # Saved model artifacts
├── reports/
│   └── dataset_feasibility_report.md
├── tests/                    # Automated tests
├── requirements.txt
├── .gitignore
└── README.md
```

## Environment Setup

1. Create and activate the virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Dataset setup:

The raw dataset (40,336 `.psv` files) is excluded from Git. Training Set A and Training Set B are placed under `dataset/raw/`.

## Current Development Status

- **Phase 1 (Project Foundation & Environment Setup):** Complete. Directory structure, Python virtual environment (`.venv`), core dependencies, and project documentation are set up.
- ML model training, API endpoints, clinical validation, and frontend pages are not yet implemented.
