# SepsisPulse

Early sepsis risk prediction and explainable clinical decision-support prototype built on PhysioNet 2019 ICU time-series data.

## Project Structure

```text
SepsisPulse/
├── dataset/
│   └── raw/                  # PhysioNet 2019 data (excluded from Git)
├── reports/
│   └── dataset_feasibility_report.md
├── .gitignore
└── README.md
```

## Dataset Setup

The raw dataset (40,336 `.psv` files) is excluded from Git. To download Training Set A and Training Set B into `dataset/raw/challenge-2019-1.0.0/training/`:

```powershell
py -m pip install -U physionet
py -m physionet download challenge-2019 --version 1.0.0 --output "dataset\raw" -j 8
```

Then download `training_setA` and `training_setB` from `s3://physionet-open/challenge-2019/1.0.0/training/`.
