import { AlertCircle, ArrowRight, CheckCircle2, Users } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type HealthResponse, type Patient } from "../api/client";

export function CommandCenter() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.health(), api.listPatients()])
      .then(([h, p]) => {
        if (!active) return;
        setHealth(h);
        setPatients(p.patients);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to reach backend API");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Clinical Command Center</h1>
          <p className="text-sm text-slate-500">
            Real-time system status and monitored ICU patient registry.
          </p>
        </div>
        <Link
          to="/patients"
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          Manage Patients
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
          <div>
            <div className="font-medium">Backend connection error</div>
            <div className="text-rose-700">{error}</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            API & Model Status
          </div>
          <div className="mt-2 flex items-center gap-2">
            {loading ? (
              <span className="text-sm text-slate-400">Checking...</span>
            ) : health?.model_ready ? (
              <>
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                <span className="text-lg font-semibold text-slate-900">Ready</span>
              </>
            ) : (
              <>
                <AlertCircle className="h-5 w-5 text-amber-600" />
                <span className="text-lg font-semibold text-slate-900">
                  {health ? health.status : "Unavailable"}
                </span>
              </>
            )}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {health?.feature_count ? `${health.feature_count} causal features aligned` : "No model loaded"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Registered Patients
          </div>
          <div className="mt-2 flex items-center gap-2">
            <Users className="h-5 w-5 text-slate-700" />
            <span className="text-lg font-semibold text-slate-900">
              {loading ? "—" : patients.length}
            </span>
          </div>
          <div className="mt-1 text-xs text-slate-500">Stored in SQLite patient registry</div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Inference Mode
          </div>
          <div className="mt-2 text-lg font-semibold text-slate-900">Causal LightGBM</div>
          <div className="mt-1 text-xs text-slate-500">Uncalibrated risk score + SHAP</div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Monitored Patients</h2>
          <span className="text-xs text-slate-500">{patients.length} total</span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading patients...</div>
        ) : patients.length === 0 ? (
          <div className="p-8 text-center">
            <p className="text-sm text-slate-600">No patients registered yet.</p>
            <Link
              to="/patients"
              className="mt-3 inline-flex items-center gap-1.5 text-sm font-medium text-slate-900 underline"
            >
              Register first patient
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3 font-medium">Patient ID</th>
                  <th className="px-5 py-3 font-medium">Age</th>
                  <th className="px-5 py-3 font-medium">Gender</th>
                  <th className="px-5 py-3 font-medium">Hosp Adm Time</th>
                  <th className="px-5 py-3 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {patients.map((p) => (
                  <tr key={p.patient_id} className="hover:bg-slate-50">
                    <td className="px-5 py-3 font-mono text-xs text-slate-900">{p.patient_id}</td>
                    <td className="px-5 py-3 text-slate-700">{p.age ?? "—"}</td>
                    <td className="px-5 py-3 text-slate-700">
                      {p.gender === 1 ? "Male (1)" : p.gender === 0 ? "Female (0)" : "—"}
                    </td>
                    <td className="px-5 py-3 text-slate-700">{p.hosp_adm_time ?? "—"}</td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        to={`/patients/${encodeURIComponent(p.patient_id)}`}
                        className="text-xs font-medium text-slate-900 hover:underline"
                      >
                        Open Detail →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
