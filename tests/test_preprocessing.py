"""Tests for Phase 3 preprocessing pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.preprocess import EXPECTED_COLUMNS, process_patient_file, run_preprocessing


def _make_psv(path: Path, rows: list[dict]) -> None:
    data = []
    for r in rows:
        base = {c: np.nan for c in EXPECTED_COLUMNS}
        base["Age"] = 60.0
        base["Gender"] = 1
        base["HospAdmTime"] = -2.0
        base.update(r)
        data.append(base)
    pd.DataFrame(data, columns=EXPECTED_COLUMNS).to_csv(path, sep="|", index=False)


def test_process_patient_file_preserves_nan_and_flags(tmp_path: Path) -> None:
    psv = tmp_path / "p999001.psv"
    _make_psv(
        psv,
        [
            {"ICULOS": 1, "HR": 0.0, "O2Sat": np.nan, "SepsisLabel": 1},
            {"ICULOS": 2, "HR": 80.0, "O2Sat": 98.0, "SepsisLabel": 1},
        ],
    )
    df, manifest = process_patient_file(psv, "A")
    assert df["HR"].iloc[0] == 0.0
    assert pd.isna(df["O2Sat"].iloc[0])
    assert manifest["flag_starts_at_sepsis_1"] is True
    assert manifest["flag_ends_before_onset_ref"] is True  # last=2 < 1+6=7
    assert manifest["non_monotonic_iculos"] is False


def test_run_preprocessing_idempotent(tmp_path: Path) -> None:
    set_a = tmp_path / "setA"
    set_b = tmp_path / "setB"
    out = tmp_path / "out"
    set_a.mkdir()
    set_b.mkdir()

    _make_psv(set_a / "p001.psv", [{"ICULOS": 1, "SepsisLabel": 0}, {"ICULOS": 2, "SepsisLabel": 0}])
    _make_psv(set_b / "p002.psv", [{"ICULOS": 1, "SepsisLabel": 0}, {"ICULOS": 2, "SepsisLabel": 1}])

    s1 = run_preprocessing(set_a, set_b, out)
    s2 = run_preprocessing(set_a, set_b, out)

    assert s1 == s2
    assert s2["total_patients"] == 2
    assert s2["total_rows"] == 4
    processed = pd.read_csv(out / "sepsis_processed.csv.gz")
    assert len(processed) == 4


def test_processed_dataset_reconciliation() -> None:
    summary_path = Path(r"F:\SepsisPulse\dataset\processed\preprocessing_summary.json")
    manifest_path = Path(r"F:\SepsisPulse\dataset\processed\patient_manifest.csv")
    assert summary_path.exists(), "Run preprocess.py before running reconciliation test."
    assert manifest_path.exists()

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["total_patients"] == 40336
    assert summary["patients_a"] == 20336
    assert summary["patients_b"] == 20000
    assert summary["total_rows"] == 1552210
    assert summary["total_pos_rows"] == 27916
    assert summary["sepsis_positive_patients"] == 2932
    assert summary["flag_starts_at_sepsis_1"] == 426
    assert summary["flag_ends_before_onset_ref"] == 15
    assert summary["flag_ends_at_onset_ref"] == 4
    assert summary["non_monotonic_iculos"] == 0
    assert summary["has_duplicate_iculos"] == 0
    assert summary["has_gap_iculos"] == 0
