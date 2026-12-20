"""Read-only PhysioNet 2019 dataset catalogue and patient .psv loader."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from src.models.predict import INPUT_COLUMNS, PROJECT_ROOT

MANIFEST_PATH = PROJECT_ROOT / "dataset" / "processed" / "patient_manifest.csv"
RAW_TRAINING_DIR = PROJECT_ROOT / "dataset" / "raw" / "challenge-2019-1.0.0" / "training"
PATIENT_ID_RE = re.compile(r"^p\d{6}$")


@lru_cache(maxsize=1)
def _load_manifest() -> pd.DataFrame:
    if not MANIFEST_PATH.is_file():
        raise FileNotFoundError(f"Patient manifest not found: {MANIFEST_PATH}")
    return pd.read_csv(
        MANIFEST_PATH,
        usecols=["patient_id", "cohort", "row_count", "missing_cells", "missing_pct"],
    )


def list_physionet_patients(
    search: str | None = None, limit: int = 20, offset: int = 0
) -> tuple[int, list[dict[str, Any]]]:
    df = _load_manifest()
    if search:
        q = search.strip().lower()
        df = df[df["patient_id"].str.lower().str.contains(q, regex=False)]
    total = int(len(df))
    page = df.iloc[offset : offset + limit]
    items = [
        {
            "patient_id": str(r["patient_id"]),
            "cohort": str(r["cohort"]),
            "row_count": int(r["row_count"]),
            "missing_cells": int(r["missing_cells"]),
            "missing_pct": float(r["missing_pct"]),
            "source": "physionet_2019",
        }
        for _, r in page.iterrows()
    ]
    return total, items


def find_psv_path(patient_id: str) -> Path:
    if not PATIENT_ID_RE.match(patient_id):
        raise ValueError(f"Invalid PhysioNet patient ID: {patient_id}")
    for sub in ("training_setA", "training_setB"):
        candidate = RAW_TRAINING_DIR / sub / f"{patient_id}.psv"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"PhysioNet .psv file not found for patient: {patient_id}")


def load_physionet_patient(patient_id: str) -> dict[str, Any]:
    psv_path = find_psv_path(patient_id)
    df = pd.read_csv(psv_path, sep="|")
    if df.empty:
        raise ValueError(f"Empty .psv file for patient: {patient_id}")

    # Strictly strip SepsisLabel so outcome labels never enter inference or UI
    if "SepsisLabel" in df.columns:
        df = df.drop(columns=["SepsisLabel"])

    for col in INPUT_COLUMNS:
        if col not in df.columns:
            df[col] = None

    df = df[INPUT_COLUMNS].sort_values("ICULOS", kind="mergesort").reset_index(drop=True)
    records: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        rec: dict[str, Any] = {}
        for col in INPUT_COLUMNS:
            val = row[col]
            if pd.isna(val):
                rec[col] = None
            elif col == "ICULOS":
                rec[col] = int(val)
            else:
                rec[col] = float(val)
        records.append(rec)

    manifest = _load_manifest()
    meta_rows = manifest[manifest["patient_id"] == patient_id]
    cohort = str(meta_rows.iloc[0]["cohort"]) if not meta_rows.empty else "unknown"

    return {
        "patient_id": patient_id,
        "cohort": cohort,
        "row_count": len(records),
        "source": "physionet_2019",
        "observations": records,
    }
