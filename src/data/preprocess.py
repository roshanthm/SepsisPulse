"""Incremental preprocessing pipeline for PhysioNet 2019 Sepsis Challenge data."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

EXPECTED_COLUMNS: list[str] = [
    "HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2",
    "BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "SaO2", "AST", "BUN",
    "Alkalinephos", "Calcium", "Chloride", "Creatinine", "Bilirubin_direct",
    "Glucose", "Lactate", "Magnesium", "Phosphate", "Potassium",
    "Bilirubin_total", "TroponinI", "Hct", "Hgb", "PTT", "WBC",
    "Fibrinogen", "Platelets", "Age", "Gender", "Unit1", "Unit2",
    "HospAdmTime", "ICULOS", "SepsisLabel",
]


def process_patient_file(
    fpath: Path, cohort: str
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Read, validate, and extract quality metadata for a single patient .psv file."""
    df = pd.read_csv(fpath, sep="|")

    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            f"Unexpected columns in {fpath.name}: {list(df.columns)}"
        )

    # Validate numeric types
    for col in EXPECTED_COLUMNS:
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise TypeError(f"Non-numeric column {col} in {fpath.name}")

    patient_id = fpath.stem
    n_rows = len(df)
    iculos = df["ICULOS"].to_numpy()
    labels = df["SepsisLabel"].to_numpy()

    # Chronology checks
    if n_rows > 1:
        diffs = np.diff(iculos)
        non_monotonic = bool(np.any(diffs <= 0))
        has_dup_iculos = bool(np.any(diffs == 0))
        has_gap_iculos = bool(np.any(diffs > 1))
    else:
        non_monotonic = False
        has_dup_iculos = False
        has_gap_iculos = False

    # Missingness summary (across the 40 feature/metadata columns, excluding target)
    total_cells = n_rows * len(EXPECTED_COLUMNS)
    missing_cells = int(df.isna().sum().sum())
    missing_pct = round(100.0 * missing_cells / total_cells, 2) if total_cells else 0.0

    # Label summary & quality flags
    pos_mask = labels == 1
    pos_count = int(pos_mask.sum())
    neg_count = n_rows - pos_count
    sepsis_positive = pos_count > 0

    if sepsis_positive:
        first_pos_iculos = int(iculos[pos_mask][0])
        last_pos_iculos = int(iculos[pos_mask][-1])
        last_iculos = int(iculos[-1])
        onset_ref = first_pos_iculos + 6
        flag_starts_at_1 = bool(labels[0] == 1)
        flag_ends_before_onset_ref = bool(last_iculos < onset_ref)
        flag_ends_at_onset_ref = bool(last_iculos == onset_ref)
    else:
        first_pos_iculos = None
        last_pos_iculos = None
        flag_starts_at_1 = False
        flag_ends_before_onset_ref = False
        flag_ends_at_onset_ref = False

    # Add patient_id and cohort at the front without modifying original values
    out_df = df.copy()
    out_df.insert(0, "cohort", cohort)
    out_df.insert(0, "patient_id", patient_id)

    manifest_row: dict[str, Any] = {
        "patient_id": patient_id,
        "cohort": cohort,
        "row_count": n_rows,
        "missing_cells": missing_cells,
        "missing_pct": missing_pct,
        "sepsis_positive": sepsis_positive,
        "pos_row_count": pos_count,
        "neg_row_count": neg_count,
        "first_pos_iculos": first_pos_iculos,
        "last_pos_iculos": last_pos_iculos,
        "non_monotonic_iculos": non_monotonic,
        "has_duplicate_iculos": has_dup_iculos,
        "has_gap_iculos": has_gap_iculos,
        "flag_starts_at_sepsis_1": flag_starts_at_1,
        "flag_ends_before_onset_ref": flag_ends_before_onset_ref,
        "flag_ends_at_onset_ref": flag_ends_at_onset_ref,
    }
    return out_df, manifest_row


def run_preprocessing(
    set_a_dir: Path,
    set_b_dir: Path,
    output_dir: Path,
) -> dict[str, Any]:
    """Run incremental preprocessing over Training Set A and B."""
    output_dir.mkdir(parents=True, exist_ok=True)
    processed_path = output_dir / "sepsis_processed.csv.gz"
    manifest_path = output_dir / "patient_manifest.csv"
    summary_path = output_dir / "preprocessing_summary.json"

    files_a = sorted(set_a_dir.glob("*.psv"))
    files_b = sorted(set_b_dir.glob("*.psv"))
    all_files = [("A", f) for f in files_a] + [("B", f) for f in files_b]

    manifest_rows: list[dict[str, Any]] = []
    total_rows = 0
    total_pos_rows = 0

    # Overwrite output file cleanly on each run (idempotent)
    with gzip.open(processed_path, "wt", encoding="utf-8", newline="") as gz_out:
        for idx, (cohort, fpath) in enumerate(all_files):
            out_df, manifest_row = process_patient_file(fpath, cohort)
            out_df.to_csv(gz_out, index=False, header=(idx == 0))
            manifest_rows.append(manifest_row)
            total_rows += manifest_row["row_count"]
            total_pos_rows += manifest_row["pos_row_count"]

    manifest_df = pd.DataFrame(manifest_rows)
    manifest_df.to_csv(manifest_path, index=False)

    summary = {
        "total_patients": len(manifest_rows),
        "patients_a": len(files_a),
        "patients_b": len(files_b),
        "total_rows": total_rows,
        "total_pos_rows": total_pos_rows,
        "total_neg_rows": total_rows - total_pos_rows,
        "sepsis_positive_patients": int(manifest_df["sepsis_positive"].sum()),
        "flag_starts_at_sepsis_1": int(manifest_df["flag_starts_at_sepsis_1"].sum()),
        "flag_ends_before_onset_ref": int(manifest_df["flag_ends_before_onset_ref"].sum()),
        "flag_ends_at_onset_ref": int(manifest_df["flag_ends_at_onset_ref"].sum()),
        "non_monotonic_iculos": int(manifest_df["non_monotonic_iculos"].sum()),
        "has_duplicate_iculos": int(manifest_df["has_duplicate_iculos"].sum()),
        "has_gap_iculos": int(manifest_df["has_gap_iculos"].sum()),
        "output_format": "csv.gz",
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    base = Path(r"F:\SepsisPulse")
    res = run_preprocessing(
        set_a_dir=base / "dataset" / "raw" / "challenge-2019-1.0.0" / "training" / "training_setA",
        set_b_dir=base / "dataset" / "raw" / "challenge-2019-1.0.0" / "training" / "training_setB",
        output_dir=base / "dataset" / "processed",
    )
    print(json.dumps(res, indent=2))
