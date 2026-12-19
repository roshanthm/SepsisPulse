"""Phase 8.4: SQLite patient, observation, and prediction-history storage."""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

OBSERVATION_COLS: list[str] = [
    "HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2",
    "BaseExcess", "HCO3", "FiO2", "pH", "PaCO2", "SaO2", "AST", "BUN",
    "Alkalinephos", "Calcium", "Chloride", "Creatinine", "Bilirubin_direct",
    "Glucose", "Lactate", "Magnesium", "Phosphate", "Potassium",
    "Bilirubin_total", "TroponinI", "Hct", "Hgb", "PTT", "WBC",
    "Fibrinogen", "Platelets",
]

DEFAULT_DB_PATH = Path(r"F:\SepsisPulse\data\sepsispulse.db")


class PatientStorage:
    """SQLite storage layer for non-identifying patient profiles, observations, and predictions."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        obs_col_defs = ",\n    ".join(f"{c} REAL" for c in OBSERVATION_COLS)
        with self.transaction() as conn:
            conn.executescript(
                f"""
                CREATE TABLE IF NOT EXISTS patients (
                    patient_id TEXT PRIMARY KEY,
                    age REAL,
                    gender INTEGER,
                    unit1 REAL,
                    unit2 REAL,
                    hosp_adm_time REAL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS observations (
                    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_id TEXT NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
                    ICULOS INTEGER NOT NULL CHECK (ICULOS >= 1),
                    {obs_col_defs},
                    recorded_at TEXT NOT NULL,
                    UNIQUE(patient_id, ICULOS)
                );

                CREATE INDEX IF NOT EXISTS idx_obs_patient_iculos
                    ON observations(patient_id, ICULOS);

                CREATE TABLE IF NOT EXISTS predictions (
                    prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patient_id TEXT NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
                    ICULOS INTEGER NOT NULL CHECK (ICULOS >= 1),
                    model_id TEXT NOT NULL,
                    score_type TEXT NOT NULL DEFAULT 'uncalibrated_model_score',
                    score_value REAL NOT NULL,
                    predicted_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_pred_patient_iculos
                    ON predictions(patient_id, ICULOS);
                """
            )

    def create_patient(
        self,
        age: float | None = None,
        gender: int | None = None,
        unit1: float | None = None,
        unit2: float | None = None,
        hosp_adm_time: float | None = None,
    ) -> str:
        patient_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        with self.transaction() as conn:
            conn.execute(
                """
                INSERT INTO patients (patient_id, age, gender, unit1, unit2, hosp_adm_time, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (patient_id, age, gender, unit1, unit2, hosp_adm_time, now),
            )
        return patient_id

    def get_patient(self, patient_id: str) -> dict[str, Any] | None:
        with self.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM patients WHERE patient_id = ?", (patient_id,)
            ).fetchone()
            return dict(row) if row is not None else None

    def list_patients(self, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM patients ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_observation(self, patient_id: str, obs: dict[str, Any]) -> int:
        if "SepsisLabel" in obs:
            raise ValueError("SepsisLabel cannot be stored as a patient observation")
        if "ICULOS" not in obs or obs["ICULOS"] is None:
            raise ValueError("ICULOS is required")

        now = datetime.now(timezone.utc).isoformat()
        cols = ["patient_id", "ICULOS"] + OBSERVATION_COLS + ["recorded_at"]
        vals = [patient_id, int(obs["ICULOS"])] + [obs.get(c, None) for c in OBSERVATION_COLS] + [now]
        placeholders = ", ".join(["?"] * len(cols))
        col_list = ", ".join(cols)

        with self.transaction() as conn:
            cur = conn.execute(
                f"INSERT INTO observations ({col_list}) VALUES ({placeholders})",
                vals,
            )
            return int(cur.lastrowid)

    def get_observations(self, patient_id: str) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM observations WHERE patient_id = ? ORDER BY ICULOS ASC",
                (patient_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_prediction(
        self,
        patient_id: str,
        iculos: int,
        score_value: float,
        model_id: str = "sepsispulse_lightgbm",
        score_type: str = "uncalibrated_model_score",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self.transaction() as conn:
            cur = conn.execute(
                """
                INSERT INTO predictions (patient_id, ICULOS, model_id, score_type, score_value, predicted_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (patient_id, int(iculos), model_id, score_type, float(score_value), now),
            )
            return int(cur.lastrowid)

    def get_predictions(self, patient_id: str) -> list[dict[str, Any]]:
        with self.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM predictions WHERE patient_id = ? ORDER BY ICULOS ASC, prediction_id ASC",
                (patient_id,),
            ).fetchall()
            return [dict(r) for r in rows]
