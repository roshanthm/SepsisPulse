import { AlertCircle, Bell, Check, CheckCircle2, Info } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type AlertPolicy, type AlertRecord } from "../api/client";

const PAGE_SIZE = 20;

const STATUS_BADGE: Record<AlertRecord["status"], string> = {
  Active: "bg-rose-50 text-rose-700 border-rose-200",
  Acknowledged: "bg-amber-50 text-amber-700 border-amber-200",
  Resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
};

export function AlertManagement() {
  const [alerts, setAlerts] = useState<AlertRecord[]>([]);
  const [policy, setPolicy] = useState<AlertPolicy | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [patientFilter, setPatientFilter] = useState<string>("");
  const [offset, setOffset] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [busyAlertId, setBusyAlertId] = useState<string | null>(null);

  const loadAlerts = useCallback(() => {
    setLoading(true);
    Promise.all([
      api.listAlerts({
        status: statusFilter || undefined,
        patient_id: patientFilter.trim() || undefined,
        limit: PAGE_SIZE,
        offset,
      }),
      api.getAlertPolicy(),
    ])
      .then(([res, pol]) => {
        setAlerts(res.alerts);
        setPolicy(pol);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load alerts");
      })
      .finally(() => setLoading(false));
  }, [statusFilter, patientFilter, offset]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  const handleAcknowledge = async (alert: AlertRecord) => {
    if (busyAlertId) return;
    setBusyAlertId(alert.alert_id);
    setError(null);
    try {
      await api.acknowledgeAlert(alert.patient_id, alert.alert_id);
      loadAlerts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to acknowledge alert");
    } finally {
      setBusyAlertId(null);
    }
  };

  const handleResolve = async (alert: AlertRecord) => {
    if (busyAlertId) return;
    setBusyAlertId(alert.alert_id);
    setError(null);
    try {
      await api.resolveAlert(alert.patient_id, alert.alert_id);
      loadAlerts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve alert");
    } finally {
      setBusyAlertId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Alert Management</h1>
        <p className="text-sm text-slate-500">
          Review and manage persisted research alerts generated from uncalibrated model scores.
        </p>
      </div>

      {/* Persistent Experimental Notice */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
        <Info className="h-4 w-4 shrink-0 text-amber-700 mt-0.5" />
        <div className="space-y-1">
          <div className="font-medium">
            Experimental research alerts. These signals are generated from an uncalibrated model and
            are not clinical diagnoses or validated hospital alarms.
          </div>
          {policy && (
            <div className="text-amber-800">
              Policy: <span className="font-mono">{policy.policy_version}</span> · Threshold:{" "}
              <span className="font-mono">{policy.threshold}</span> · Cooldown:{" "}
              <span className="font-mono">{policy.cooldown_hours}h</span> · Consecutive:{" "}
              <span className="font-mono">{policy.consecutive_hours}h</span>
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
          <div>{error}</div>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-3 rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Alert status filter">
          {["", "Active", "Acknowledged", "Resolved"].map((s) => (
            <button
              key={s || "All"}
              type="button"
              onClick={() => {
                setStatusFilter(s);
                setOffset(0);
              }}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                statusFilter === s
                  ? "bg-slate-900 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {s || "All"}
            </button>
          ))}
        </div>

        <div className="sm:ml-auto flex items-center gap-2">
          <input
            type="text"
            value={patientFilter}
            onChange={(e) => {
              setPatientFilter(e.target.value);
              setOffset(0);
            }}
            placeholder="Filter by Patient ID..."
            aria-label="Filter by Patient ID"
            className="w-full sm:w-64 rounded-lg border border-slate-300 px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
          />
        </div>
      </div>

      {/* Alerts Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-slate-600" />
            <h2 className="text-sm font-semibold text-slate-900">Persisted Alerts</h2>
          </div>
          <span className="text-xs text-slate-500">
            Showing {alerts.length} (offset {offset})
          </span>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading alerts...</div>
        ) : alerts.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No alerts found matching the current filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Patient ID</th>
                  <th className="px-4 py-2.5 font-medium">ICULOS</th>
                  <th className="px-4 py-2.5 font-medium">Uncalibrated Score</th>
                  <th className="px-4 py-2.5 font-medium">Threshold</th>
                  <th className="px-4 py-2.5 font-medium">Policy</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium">Created</th>
                  <th className="px-4 py-2.5 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {alerts.map((a) => {
                  const isBusy = busyAlertId === a.alert_id;
                  return (
                    <tr key={a.alert_id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 font-mono text-xs">
                        <Link
                          to={`/patients/${encodeURIComponent(a.patient_id)}`}
                          className="text-slate-900 hover:underline"
                        >
                          {a.patient_id}
                        </Link>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-xs text-slate-700">
                        {a.trigger_iculos}
                      </td>
                      <td className="px-4 py-2.5 font-semibold text-slate-900">
                        {a.trigger_score.toFixed(4)}
                      </td>
                      <td className="px-4 py-2.5 text-slate-600">{a.threshold.toFixed(2)}</td>
                      <td className="px-4 py-2.5 font-mono text-xs text-slate-600">
                        {a.policy_version}
                      </td>
                      <td className="px-4 py-2.5">
                        <span
                          className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${STATUS_BADGE[a.status]}`}
                        >
                          {a.status}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-xs text-slate-500">
                        {new Date(a.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-2.5 text-right space-x-1.5 whitespace-nowrap">
                        {a.status === "Active" && (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => handleAcknowledge(a)}
                            className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                          >
                            <Check className="h-3 w-3" />
                            Acknowledge
                          </button>
                        )}
                        {a.status !== "Resolved" && (
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => handleResolve(a)}
                            className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                          >
                            <CheckCircle2 className="h-3 w-3" />
                            Resolve
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="px-5 py-3 border-t border-slate-200 flex items-center justify-between text-xs">
          <button
            type="button"
            disabled={offset === 0 || loading}
            onClick={() => setOffset((o) => Math.max(0, o - PAGE_SIZE))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            Previous
          </button>
          <button
            type="button"
            disabled={alerts.length < PAGE_SIZE || loading}
            onClick={() => setOffset((o) => o + PAGE_SIZE)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
