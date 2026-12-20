"""Pydantic request and response schemas for SepsisPulse FastAPI backend."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class HourlyObservation(BaseModel):
    """Single hourly patient observation; forbids extra fields such as SepsisLabel."""

    model_config = ConfigDict(extra="forbid")

    ICULOS: int = Field(..., ge=1, description="ICU length of stay in hours (>= 1)")
    HR: Optional[float] = None
    O2Sat: Optional[float] = None
    Temp: Optional[float] = None
    SBP: Optional[float] = None
    MAP: Optional[float] = None
    DBP: Optional[float] = None
    Resp: Optional[float] = None
    EtCO2: Optional[float] = None
    BaseExcess: Optional[float] = None
    HCO3: Optional[float] = None
    FiO2: Optional[float] = None
    pH: Optional[float] = None
    PaCO2: Optional[float] = None
    SaO2: Optional[float] = None
    AST: Optional[float] = None
    BUN: Optional[float] = None
    Alkalinephos: Optional[float] = None
    Calcium: Optional[float] = None
    Chloride: Optional[float] = None
    Creatinine: Optional[float] = None
    Bilirubin_direct: Optional[float] = None
    Glucose: Optional[float] = None
    Lactate: Optional[float] = None
    Magnesium: Optional[float] = None
    Phosphate: Optional[float] = None
    Potassium: Optional[float] = None
    Bilirubin_total: Optional[float] = None
    TroponinI: Optional[float] = None
    Hct: Optional[float] = None
    Hgb: Optional[float] = None
    PTT: Optional[float] = None
    WBC: Optional[float] = None
    Fibrinogen: Optional[float] = None
    Platelets: Optional[float] = None
    Age: Optional[float] = None
    Gender: Optional[float] = None
    Unit1: Optional[float] = None
    Unit2: Optional[float] = None
    HospAdmTime: Optional[float] = None


class PredictRequest(BaseModel):
    """Request payload for /predict and /replay."""

    records: list[HourlyObservation] = Field(..., min_length=1)
    include_shap: bool = False
    top_k_shap: int = Field(default=5, ge=1, le=20)

    @model_validator(mode="after")
    def check_unique_iculos(self) -> "PredictRequest":
        hours = [r.ICULOS for r in self.records]
        if len(hours) != len(set(hours)):
            raise ValueError("Duplicate ICULOS values are not permitted")
        return self


class ShapFeatureContribution(BaseModel):
    feature: str
    value: Optional[float] = None
    shap_value: float
    direction: str


class PredictionResponse(BaseModel):
    iculos: int
    uncalibrated_model_score: float
    base_value_margin: Optional[float] = None
    raw_margin: Optional[float] = None
    top_shap_features: Optional[list[ShapFeatureContribution]] = None


class ReplayResponse(BaseModel):
    trajectory: list[PredictionResponse]


class HealthResponse(BaseModel):
    status: str
    model_ready: bool
    model_name: str
    feature_count: Optional[int] = None


class PatientCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    age: Optional[float] = None
    gender: Optional[int] = Field(default=None, ge=0, le=1)
    unit1: Optional[float] = None
    unit2: Optional[float] = None
    hosp_adm_time: Optional[float] = None


class PatientResponse(BaseModel):
    patient_id: str
    age: Optional[float] = None
    gender: Optional[int] = None
    unit1: Optional[float] = None
    unit2: Optional[float] = None
    hosp_adm_time: Optional[float] = None
    created_at: str


class PatientListResponse(BaseModel):
    patients: list[PatientResponse]


class StoredPredictOptions(BaseModel):
    include_shap: bool = False
    top_k_shap: int = Field(default=5, ge=1, le=20)


class AlertPolicyResponse(BaseModel):
    threshold: float
    cooldown_hours: int
    consecutive_hours: int
    policy_version: str
    is_experimental: bool
    notes: str


class EvaluateAlertsRequest(BaseModel):
    threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    cooldown_hours: Optional[int] = Field(default=None, ge=0)
    consecutive_hours: Optional[int] = Field(default=None, ge=1)
    policy_version: Optional[str] = None


class AlertResponse(BaseModel):
    alert_id: str
    patient_id: str
    trigger_iculos: int
    trigger_score: float
    threshold: float
    policy_version: str
    status: str
    created_at: str
    acknowledged_at: Optional[str] = None
    resolved_at: Optional[str] = None
    prediction_id: Optional[int] = None
    explanation_ref: Optional[str] = None


class AlertListResponse(BaseModel):
    alerts: list[AlertResponse]
