export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export interface HealthResponse {
  status: string;
  model_ready: boolean;
  feature_count: number | null;
}

export interface Patient {
  patient_id: string;
  age?: number | null;
  gender?: number | null;
  unit1?: number | null;
  unit2?: number | null;
  hosp_adm_time?: number | null;
  created_at?: string;
}

export interface PatientCreate {
  age?: number | null;
  gender?: number | null;
  unit1?: number | null;
  unit2?: number | null;
  hosp_adm_time?: number | null;
}

export interface ShapFeature {
  feature: string;
  value: number | null;
  shap_value: number;
  direction: string;
}

export interface PredictionResult {
  iculos: number;
  uncalibrated_model_score: number;
  base_value_margin?: number | null;
  raw_margin?: number | null;
  top_shap_features?: ShapFeature[] | null;
}

export interface ObservationRecord {
  ICULOS: number;
  HR?: number | null;
  O2Sat?: number | null;
  Temp?: number | null;
  SBP?: number | null;
  MAP?: number | null;
  DBP?: number | null;
  Resp?: number | null;
  [key: string]: number | null | undefined;
}

export interface AlertPolicy {
  threshold: number;
  cooldown_hours: number;
  consecutive_hours: number;
  policy_version: string;
  is_experimental: boolean;
  notes: string;
}

export interface AlertRecord {
  alert_id: string;
  patient_id: string;
  trigger_iculos: number;
  trigger_score: number;
  threshold: number;
  policy_version: string;
  status: "Active" | "Acknowledged" | "Resolved";
  created_at: string;
  acknowledged_at?: string | null;
  resolved_at?: string | null;
  prediction_id?: number | null;
  explanation_ref?: string | null;
}

export interface PhysioNetPatientSummary {
  patient_id: string;
  cohort: string;
  row_count: number;
  missing_cells: number;
  missing_pct: number;
  source: string;
}

export interface PhysioNetPatientDetail {
  patient_id: string;
  cohort: string;
  row_count: number;
  source: string;
  observations: ObservationRecord[];
}

class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/health"),
  listPatients: () => request<{ patients: Patient[] }>("/patients"),
  getPatient: (id: string) => request<Patient>(`/patients/${encodeURIComponent(id)}`),
  createPatient: (payload: PatientCreate) =>
    request<Patient>("/patients", { method: "POST", body: JSON.stringify(payload) }),
  getObservations: (id: string) =>
    request<{ observations: ObservationRecord[] }>(
      `/patients/${encodeURIComponent(id)}/observations`
    ),
  addObservation: (id: string, obs: ObservationRecord) =>
    request<ObservationRecord>(`/patients/${encodeURIComponent(id)}/observations`, {
      method: "POST",
      body: JSON.stringify(obs),
    }),
  predictPatient: (id: string, includeShap = true, topKShap = 5) =>
    request<PredictionResult>(`/patients/${encodeURIComponent(id)}/predict`, {
      method: "POST",
      body: JSON.stringify({ include_shap: includeShap, top_k_shap: topKShap }),
    }),
  replayPatient: (id: string, includeShap = false) =>
    request<{ trajectory: PredictionResult[] }>(
      `/patients/${encodeURIComponent(id)}/replay`,
      {
        method: "POST",
        body: JSON.stringify({ include_shap: includeShap }),
      }
    ),
  getAlertPolicy: () => request<AlertPolicy>("/alerts/policy"),
  listAlerts: (params?: {
    status?: string;
    patient_id?: string;
    limit?: number;
    offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set("status", params.status);
    if (params?.patient_id) qs.set("patient_id", params.patient_id);
    if (params?.limit !== undefined) qs.set("limit", String(params.limit));
    if (params?.offset !== undefined) qs.set("offset", String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<{ alerts: AlertRecord[] }>(`/alerts${suffix}`);
  },
  listPatientAlerts: (id: string, status?: string) => {
    const suffix = status ? `?status=${encodeURIComponent(status)}` : "";
    return request<{ alerts: AlertRecord[] }>(
      `/patients/${encodeURIComponent(id)}/alerts${suffix}`
    );
  },
  evaluatePatientAlerts: (id: string) =>
    request<{ alerts: AlertRecord[] }>(
      `/patients/${encodeURIComponent(id)}/alerts/evaluate`,
      { method: "POST", body: JSON.stringify({}) }
    ),
  acknowledgeAlert: (patientId: string, alertId: string) =>
    request<AlertRecord>(
      `/patients/${encodeURIComponent(patientId)}/alerts/${encodeURIComponent(alertId)}/acknowledge`,
      { method: "POST" }
    ),
  resolveAlert: (patientId: string, alertId: string) =>
    request<AlertRecord>(
      `/patients/${encodeURIComponent(patientId)}/alerts/${encodeURIComponent(alertId)}/resolve`,
      { method: "POST" }
    ),
  listPhysionetPatients: (params?: { search?: string; limit?: number; offset?: number }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.limit !== undefined) qs.set("limit", String(params.limit));
    if (params?.offset !== undefined) qs.set("offset", String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<{ total: number; patients: PhysioNetPatientSummary[] }>(
      `/physionet/patients${suffix}`
    );
  },
  getPhysionetPatient: (patientId: string) =>
    request<PhysioNetPatientDetail>(`/physionet/patients/${encodeURIComponent(patientId)}`),
  replayPhysionetPatient: (patientId: string) =>
    request<{ trajectory: PredictionResult[] }>(
      `/physionet/patients/${encodeURIComponent(patientId)}/replay`,
      { method: "POST", body: JSON.stringify({ include_shap: false }) }
    ),
};
