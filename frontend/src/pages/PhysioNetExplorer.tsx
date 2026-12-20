import { AlertCircle, Database, Search } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  api,
  type PhysioNetPatientDetail,
  type PhysioNetPatientSummary,
  type PredictionResult,
} from "../api/client";
import { ClinicalTimeline } from "../components/ClinicalTimeline";
import { RiskTrajectory } from "../components/RiskTrajectory";

const PAGE_SIZE = 15;

export function PhysioNetExplorer() {
  const [patients, setPatients] = useState<PhysioNetPatientSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [listLoading, setListLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selected, setSelected] = useState<PhysioNetPatientDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [trajectory, setTrajectory] = useState<PredictionResult[]>([]);
  const [replayLoading, setReplayLoading] = useState(false);
  const [replayError, setReplayError] = useState<string | null>(null);

  const loadCatalogue = useCallback(() => {
    setListLoading(true);
    api
      .listPhysionetPatients({
        search: search.trim() || undefined,
        limit: PAGE_SIZE,
        offset,
      })
      .then((res) => {
        setPatients(res.patients);
        setTotal(res.total);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load PhysioNet catalogue");
      })
      .finally(() => setListLoading(false));
  }, [search, offset]);

  useEffect(() => {
    loadCatalogue();
  }, [loadCatalogue]);

  const handleSelectPatient = async (patientId: string) => {
    setDetailLoading(true);
    setError(null);
    setTrajectory([]);
    setReplayError(null);
    try {
      const detail = await api.getPhysionetPatient(patientId);
      setSelected(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load patient .psv record");
    } finally {
      setDetailLoading(false);
    }
  };

  const handleReplay = async () => {
    if (!selected || replayLoading) return;
    setReplayLoading(true);
    setReplayError(null);
    try {
      const res = await api.replayPhysionetPatient(selected.patient_id);
      setTrajectory(res.trajectory);
    } catch (err) {
      setReplayError(err instanceof Error ? err.message : "Replay failed");
    } finally {
      setReplayLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">PhysioNet 2019 Explorer</h1>
          <p className="text-sm text-slate-500">
            Browse and replay genuine retrospective ICU patient records ({total.toLocaleString()}{" "}
            available).
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700">
          <Database className="h-3.5 w-3.5" />
          Source: physionet_2019 (Read-Only · SepsisLabel Excluded)
        </span>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <AlertCircle className="h-5 w-5 shrink-0 text-rose-600" />
          <div>{error}</div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Catalogue */}
        <div className="rounded-xl border border-slate-200 bg-white overflow-hidden flex flex-col">
          <div className="p-4 border-b border-slate-200">
            <div className="relative">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setOffset(0);
                }}
                placeholder="Search patient ID (e.g. p000001)..."
                aria-label="Search PhysioNet patient ID"
                className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>

          {listLoading ? (
            <div className="p-6 text-center text-xs text-slate-500">Loading catalogue...</div>
          ) : patients.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-500">
              No PhysioNet patients match &ldquo;{search}&rdquo;.
            </div>
          ) : (
            <div className="divide-y divide-slate-200 flex-1 overflow-y-auto max-h-[520px]">
              {patients.map((p) => {
                const isSelected = selected?.patient_id === p.patient_id;
                return (
                  <button
                    key={p.patient_id}
                    type="button"
                    onClick={() => handleSelectPatient(p.patient_id)}
                    className={`w-full text-left px-4 py-3 text-xs transition-colors flex items-center justify-between ${
                      isSelected ? "bg-slate-900 text-white" : "hover:bg-slate-50 text-slate-800"
                    }`}
                  >
                    <div>
                      <div className="font-mono font-medium">{p.patient_id}</div>
                      <div className={isSelected ? "text-slate-300" : "text-slate-500"}>
                        Cohort {p.cohort} · {p.row_count}h
                      </div>
                    </div>
                    <span className={isSelected ? "text-slate-300" : "text-slate-500"}>
                      {p.missing_pct.toFixed(1)}% miss
                    </span>
                  </button>
                );
              })}
            </div>
          )}

          <div className="px-4 py-2.5 border-t border-slate-200 flex items-center justify-between text-xs">
            <button
              type="button"
              disabled={offset === 0 || listLoading}
              onClick={() => setOffset((o) => Math.max(0, o - PAGE_SIZE))}
              className="rounded border border-slate-300 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Prev
            </button>
            <span className="text-slate-500">
              {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total.toLocaleString()}
            </span>
            <button
              type="button"
              disabled={offset + PAGE_SIZE >= total || listLoading}
              onClick={() => setOffset((o) => o + PAGE_SIZE)}
              className="rounded border border-slate-300 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </div>

        {/* Right: Selected Patient Timeline & Causal Replay */}
        <div className="lg:col-span-2 space-y-6">
          {detailLoading ? (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              Loading genuine .psv patient record...
            </div>
          ) : !selected ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center text-sm text-slate-500">
              Select a genuine PhysioNet 2019 patient from the catalogue to inspect measurements and
              run causal LightGBM replay.
            </div>
          ) : (
            <>
              <div className="rounded-xl border border-slate-200 bg-white p-4 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-base font-semibold text-slate-900">
                      {selected.patient_id}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                      PhysioNet 2019 · Cohort {selected.cohort}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {selected.row_count} ICU hours · Retrospective research record
                  </div>
                </div>
              </div>

              <RiskTrajectory
                trajectory={trajectory}
                loading={replayLoading}
                error={replayError}
                onRunReplay={handleReplay}
                canReplay={selected.observations.length > 0}
              />

              <ClinicalTimeline observations={selected.observations} />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
