import { AlertCircle, ArrowDownUp, ArrowLeft, Play, Plus } from "lucide-react";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import {
  api,
  type AlertRecord,
  type ObservationRecord,
  type Patient,
  type PredictionResult,
} from "../api/client";
import { ClinicalTimeline, VITAL_CONFIGS } from "../components/ClinicalTimeline";
import { RiskTrajectory } from "../components/RiskTrajectory";

const LAB_COLUMNS = ["Lactate", "WBC", "Creatinine", "Platelets", "Glucose"] as const;

export function PatientDetail() {
  const { patientId } = useParams<{ patientId: string }>();
  const [patient, setPatient] = useState<Patient | null>(null);
  const [observations, setObservations] = useState<ObservationRecord[]>([]);
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [trajectory, setTrajectory] = useState<PredictionResult[]>([]);
  const [alerts, setAlerts] = useState<AlertRecord[]>([]);
  const [alertsBusy, setAlertsBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionBusy, setActionBusy] = useState(false);
  const [replayLoading, setReplayLoading] = useState(false);
  const [replayError, setReplayError] = useState<string | null>(null);
  const [sortAsc, setSortAsc] = useState(true);

  const [iculos, setIculos] = useState("1");
  const [hr, setHr] = useState("");
  const [o2sat, setO2sat] = useState("");
  const [temp, setTemp] = useState("");
  const [sbp, setSbp] = useState("");
  const [dbp, setDbp] = useState("");
  const [resp, setResp] = useState("");

  const loadData = useCallback(() => {
    if (!patientId) return;
    setLoading(true);
    Promise.all([
      api.getPatient(patientId),
      api.getObservations(patientId),
      api.listPatientAlerts(patientId),
    ])
      .then(([p, obsRes, alertRes]) => {
        setPatient(p);
        setObservations(obsRes.observations);
        setAlerts(alertRes.alerts);
        const maxHr = obsRes.observations.reduce((m, o) => Math.max(m, o.ICULOS), 0);
        setIculos(String(maxHr + 1));
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load patient");
      })
      .finally(() => setLoading(false));
  }, [patientId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const sortedObservations = useMemo(() => {
    return [...observations].sort((a, b) =>
      sortAsc ? a.ICULOS - b.ICULOS : b.ICULOS - a.ICULOS
    );
  }, [observations, sortAsc]);

  const dataQuality = useMemo(() => {
    const sorted = [...observations].sort((a, b) => a.ICULOS - b.ICULOS);
    const totalHours = sorted.length;
    const latestObs = totalHours > 0 ? sorted[totalHours - 1] : null;

    const totalVitalSlots = totalHours * VITAL_CONFIGS.length;
    let missingVitalCount = 0;
    for (const obs of sorted) {
      for (const v of VITAL_CONFIGS) {
        if (obs[v.key] === null || obs[v.key] === undefined) {
          missingVitalCount += 1;
        }
      }
    }
    const availabilityPct =
      totalVitalSlots > 0
        ? Math.round(((totalVitalSlots - missingVitalCount) / totalVitalSlots) * 100)
        : 0;

    const gaps: string[] = [];
    for (let i = 1; i < sorted.length; i++) {
      const diff = sorted[i].ICULOS - sorted[i - 1].ICULOS;
      if (diff > 1) {
        gaps.push(`Hr ${sorted[i - 1].ICULOS} → Hr ${sorted[i].ICULOS} (+${diff - 1}h gap)`);
      }
    }

    return { totalHours, latestObs, missingVitalCount, availabilityPct, gaps };
  }, [observations]);

  const handleAddObservation = async (e: FormEvent) => {
    e.preventDefault();
    if (!patientId) return;
    setActionBusy(true);
    setError(null);
    try {
      await api.addObservation(patientId, {
        ICULOS: Number(iculos),
        HR: hr ? Number(hr) : null,
        O2Sat: o2sat ? Number(o2sat) : null,
        Temp: temp ? Number(temp) : null,
        SBP: sbp ? Number(sbp) : null,
        DBP: dbp ? Number(dbp) : null,
        Resp: resp ? Number(resp) : null,
      });
      setHr("");
      setO2sat("");
      setTemp("");
      setSbp("");
      setDbp("");
      setResp("");
      loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add observation");
    } finally {
      setActionBusy(false);
    }
  };

  const handlePredict = async () => {
    if (!patientId) return;
    setActionBusy(true);
    setError(null);
    try {
      const res = await api.predictPatient(patientId, true, 5);
      setPrediction(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Prediction failed");
    } finally {
      setActionBusy(false);
    }
  };

  const handleReplay = async () => {
    if (!patientId || replayLoading) return;
    setReplayLoading(true);
    setReplayError(null);
    try {
      const res = await api.replayPatient(patientId, false);
      setTrajectory(res.trajectory);
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Replay failed");
    } finally {
      setReplayLoading(false);
    }
  };

  const handleEvaluateAlerts = async () => {
    if (!patientId || alertsBusy) return;
    setAlertsBusy(true);
    setError(null);
    try {
      const res = await api.evaluatePatientAlerts(patientId);
      setAlerts(res.alerts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to evaluate alerts");
    } finally {
      setAlertsBusy(false);
    }
  };

  const handleAcknowledgeAlert = async (alertId: string) => {
    if (!patientId || alertsBusy) return;
    setAlertsBusy(true);
    setError(null);
    try {
      await api.acknowledgeAlert(patientId, alertId);
      const res = await api.listPatientAlerts(patientId);
      setAlerts(res.alerts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to acknowledge alert");
    } finally {
      setAlertsBusy(false);
    }
  };

  const handleResolveAlert = async (alertId: string) => {
    if (!patientId || alertsBusy) return;
    setAlertsBusy(true);
    setError(null);
    try {
      await api.resolveAlert(patientId, alertId);
      const res = await api.listPatientAlerts(patientId);
      setAlerts(res.alerts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve alert");
    } finally {
      setAlertsBusy(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">Loading patient record...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/patients"
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back
          </Link>
          <div>
            <h1 className="text-xl font-semibold text-slate-900 font-mono">
              {patient?.patient_id ?? patientId}
            </h1>
            <p className="text-xs text-slate-500">
              Age: {patient?.age ?? "—"} · Gender:{" "}
              {patient?.gender === 1 ? "Male" : patient?.gender === 0 ? "Female" : "—"} · Hosp Adm:{" "}
              {patient?.hosp_adm_time ?? "—"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handlePredict}
            disabled={actionBusy || observations.length === 0}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            Predict Latest
          </button>
          <button
            onClick={handleReplay}
            disabled={actionBusy || observations.length === 0}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            Replay Trajectory
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
          <div>{error}</div>
        </div>
      )}

      {/* Patient Clinical Overview & Data-Quality Insights */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Observation Hours
          </div>
          <div className="mt-1.5 text-lg font-semibold text-slate-900">
            {dataQuality.totalHours}
          </div>
          <div className="mt-0.5 text-xs text-slate-500">
            Latest ICULOS: {dataQuality.latestObs ? dataQuality.latestObs.ICULOS : "—"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Vital Availability
          </div>
          <div className="mt-1.5 text-lg font-semibold text-slate-900">
            {dataQuality.totalHours > 0 ? `${dataQuality.availabilityPct}%` : "—"}
          </div>
          <div className="mt-0.5 text-xs text-slate-500">
            {dataQuality.missingVitalCount} missing vital cells
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Time Gaps
          </div>
          <div className="mt-1.5 text-lg font-semibold text-slate-900">
            {dataQuality.gaps.length}
          </div>
          <div className="mt-0.5 text-xs text-slate-500 truncate" title={dataQuality.gaps.join(", ")}>
            {dataQuality.gaps.length > 0 ? dataQuality.gaps[0] : "Contiguous hours"}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
            Latest Vitals (Hr {dataQuality.latestObs?.ICULOS ?? "—"})
          </div>
          {dataQuality.latestObs ? (
            <div className="mt-1.5 grid grid-cols-3 gap-1 text-xs">
              {VITAL_CONFIGS.slice(0, 6).map((v) => {
                const val = dataQuality.latestObs?.[v.key];
                return (
                  <div key={String(v.key)} className="truncate">
                    <span className="text-slate-500">{String(v.key)}: </span>
                    <span className={val == null ? "text-amber-600" : "font-medium text-slate-900"}>
                      {val ?? "Miss"}
                    </span>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="mt-1.5 text-xs text-slate-500">No measurements</div>
          )}
        </div>
      </div>

      {/* Risk Trajectory */}
      <RiskTrajectory
        trajectory={trajectory}
        loading={replayLoading}
        error={replayError}
        onRunReplay={handleReplay}
        canReplay={observations.length > 0}
      />

      {/* Patient Research Alerts */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Research Alert History</h2>
            <p className="text-xs text-slate-500">
              Experimental research alerts from uncalibrated model scores — not clinical diagnoses.
            </p>
          </div>
          <button
            type="button"
            onClick={handleEvaluateAlerts}
            disabled={alertsBusy}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            {alertsBusy ? "Updating..." : "Evaluate Alerts"}
          </button>
        </div>

        {alerts.length === 0 ? (
          <div className="text-xs text-slate-500">
            No persisted alerts for this patient.
          </div>
        ) : (
          <div className="divide-y divide-slate-200 border border-slate-200 rounded-lg">
            {alerts.map((a) => (
              <div
                key={a.alert_id}
                className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 px-4 py-2.5 text-xs"
              >
                <div className="space-y-0.5">
                  <div className="font-medium text-slate-900">
                    ICULOS {a.trigger_iculos} · Score {a.trigger_score.toFixed(4)} (threshold{" "}
                    {a.threshold.toFixed(2)})
                  </div>
                  <div className="text-slate-500">
                    Status: <span className="font-medium text-slate-800">{a.status}</span> · Policy{" "}
                    <span className="font-mono">{a.policy_version}</span>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {a.status === "Active" && (
                    <button
                      type="button"
                      disabled={alertsBusy}
                      onClick={() => handleAcknowledgeAlert(a.alert_id)}
                      className="rounded-md border border-slate-300 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                    >
                      Acknowledge
                    </button>
                  )}
                  {a.status !== "Resolved" && (
                    <button
                      type="button"
                      disabled={alertsBusy}
                      onClick={() => handleResolveAlert(a.alert_id)}
                      className="rounded-md bg-slate-900 px-2.5 py-1 font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      Resolve
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Historical Measurement Timeline */}
      <ClinicalTimeline observations={observations} />

      {prediction && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">
              Latest Prediction (ICULOS {prediction.iculos})
            </h2>
            <span className="text-lg font-semibold text-slate-900">
              {prediction.uncalibrated_model_score.toFixed(4)}
            </span>
          </div>
          {prediction.top_shap_features && prediction.top_shap_features.length > 0 && (
            <div className="space-y-1.5 pt-2 border-t border-slate-100">
              <div className="text-xs font-medium text-slate-500">Top SHAP Drivers</div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {prediction.top_shap_features.map((f) => (
                  <div
                    key={f.feature}
                    className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5 text-xs"
                  >
                    <span className="font-mono text-slate-800">{f.feature}</span>
                    <span
                      className={
                        f.direction === "increases_risk" ? "text-rose-700" : "text-emerald-700"
                      }
                    >
                      {f.shap_value >= 0 ? "+" : ""}
                      {f.shap_value.toFixed(4)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <form
        onSubmit={handleAddObservation}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">Add Hourly Observation</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">ICULOS *</label>
            <input
              type="number"
              min={1}
              required
              value={iculos}
              onChange={(e) => setIculos(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">HR (bpm)</label>
            <input
              type="number"
              step="0.1"
              value={hr}
              onChange={(e) => setHr(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">O2Sat (%)</label>
            <input
              type="number"
              step="0.1"
              value={o2sat}
              onChange={(e) => setO2sat(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Temp (°C)</label>
            <input
              type="number"
              step="0.1"
              value={temp}
              onChange={(e) => setTemp(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">SBP (mmHg)</label>
            <input
              type="number"
              step="0.1"
              value={sbp}
              onChange={(e) => setSbp(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">DBP (mmHg)</label>
            <input
              type="number"
              step="0.1"
              value={dbp}
              onChange={(e) => setDbp(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Resp (/min)</label>
            <input
              type="number"
              step="0.1"
              value={resp}
              onChange={(e) => setResp(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={actionBusy}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
        >
          <Plus className="h-3.5 w-3.5" />
          Record Observation
        </button>
      </form>

      {/* Observation History */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <h2 className="text-sm font-semibold text-slate-900">Observation History</h2>
            <span className="text-xs text-slate-500">{observations.length} hours</span>
          </div>
          <button
            type="button"
            onClick={() => setSortAsc((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <ArrowDownUp className="h-3.5 w-3.5" />
            ICULOS {sortAsc ? "↑" : "↓"}
          </button>
        </div>
        {sortedObservations.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No observations recorded yet. Add an hourly observation above.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-2.5 font-medium">ICULOS</th>
                  {VITAL_CONFIGS.map((v) => (
                    <th key={String(v.key)} className="px-4 py-2.5 font-medium">
                      {String(v.key)}
                    </th>
                  ))}
                  {LAB_COLUMNS.map((lab) => (
                    <th key={lab} className="px-4 py-2.5 font-medium">
                      {lab}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {sortedObservations.map((o) => (
                  <tr key={o.ICULOS} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-mono text-xs font-medium text-slate-900">
                      {o.ICULOS}
                    </td>
                    {VITAL_CONFIGS.map((v) => {
                      const val = o[v.key];
                      return (
                        <td key={String(v.key)} className="px-4 py-2.5">
                          {val === null || val === undefined ? (
                            <span className="text-xs text-slate-400 italic">Missing</span>
                          ) : (
                            <span className="text-slate-700">{val}</span>
                          )}
                        </td>
                      );
                    })}
                    {LAB_COLUMNS.map((lab) => {
                      const val = o[lab];
                      return (
                        <td key={lab} className="px-4 py-2.5">
                          {val === null || val === undefined ? (
                            <span className="text-xs text-slate-400 italic">—</span>
                          ) : (
                            <span className="text-slate-700">{val}</span>
                          )}
                        </td>
                      );
                    })}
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
