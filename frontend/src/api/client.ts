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
};
