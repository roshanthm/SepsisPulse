import { AlertCircle, ArrowDownRight, ArrowRight, ArrowUpRight, Loader2 } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PredictionResult } from "../api/client";

interface RiskTrajectoryProps {
  trajectory: PredictionResult[];
  loading: boolean;
  error: string | null;
  onRunReplay?: () => void;
  canReplay: boolean;
}

export function RiskTrajectory({
  trajectory,
  loading,
  error,
  onRunReplay,
  canReplay,
}: RiskTrajectoryProps) {
  const sorted = [...trajectory].sort((a, b) => a.iculos - b.iculos);
  const valid = sorted.filter(
    (p) =>
      p.uncalibrated_model_score !== null &&
      p.uncalibrated_model_score !== undefined &&
      !Number.isNaN(p.uncalibrated_model_score)
  );

  const latest = valid.length > 0 ? valid[valid.length - 1] : null;
  const previous = valid.length > 1 ? valid[valid.length - 2] : null;

  let highest: PredictionResult | null = null;
  for (const item of valid) {
    if (!highest || item.uncalibrated_model_score > highest.uncalibrated_model_score) {
      highest = item;
    }
  }

  const absChange =
    latest && previous
      ? Math.abs(latest.uncalibrated_model_score - previous.uncalibrated_model_score)
      : null;

  const direction =
    latest && previous
      ? latest.uncalibrated_model_score > previous.uncalibrated_model_score
        ? "Increased"
        : latest.uncalibrated_model_score < previous.uncalibrated_model_score
          ? "Decreased"
          : "Unchanged"
      : null;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            Risk Trajectory — Uncalibrated model score (0–1)
          </h2>
          <p className="text-xs text-slate-500">
            Chronological LightGBM model output across ICU hours. Scores are uncalibrated and not
            confirmed clinical probabilities.
          </p>
        </div>
        {onRunReplay && (
          <button
            type="button"
            onClick={onRunReplay}
            disabled={loading || !canReplay}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {loading ? "Replaying..." : "Replay Trajectory"}
          </button>
        )}
      </div>

      {error && (
        <div className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
          <div>{error}</div>
        </div>
      )}

      {loading ? (
        <div className="h-56 flex items-center justify-center gap-2 rounded-lg border border-dashed border-slate-200 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          Running causal replay across recorded ICU hours...
        </div>
      ) : sorted.length === 0 ? (
        <div className="h-56 flex items-center justify-center rounded-lg border border-dashed border-slate-200 text-sm text-slate-500">
          No replay trajectory generated yet. Click &ldquo;Replay Trajectory&rdquo; to compute
          hourly model scores.
        </div>
      ) : (
        <>
          {/* Factual Risk Progression Summary */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                Latest Score
              </div>
              <div className="mt-1 text-base font-semibold text-slate-900">
                {latest ? latest.uncalibrated_model_score.toFixed(4) : "—"}
              </div>
              <div className="text-[11px] text-slate-500">
                {latest ? `ICULOS ${latest.iculos}` : "Unavailable"}
              </div>
            </div>

            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                Previous Score
              </div>
              <div className="mt-1 text-base font-semibold text-slate-900">
                {previous ? previous.uncalibrated_model_score.toFixed(4) : "—"}
              </div>
              <div className="text-[11px] text-slate-500">
                {previous ? `ICULOS ${previous.iculos}` : "Single prediction"}
              </div>
            </div>

            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                Score Change
              </div>
              <div className="mt-1 flex items-center gap-1 text-base font-semibold text-slate-900">
                {absChange !== null ? (
                  <>
                    {direction === "Increased" && (
                      <ArrowUpRight className="h-4 w-4 text-rose-600" />
                    )}
                    {direction === "Decreased" && (
                      <ArrowDownRight className="h-4 w-4 text-emerald-600" />
                    )}
                    {direction === "Unchanged" && (
                      <ArrowRight className="h-4 w-4 text-slate-500" />
                    )}
                    <span>{absChange.toFixed(4)}</span>
                  </>
                ) : (
                  "—"
                )}
              </div>
              <div className="text-[11px] text-slate-500">{direction ?? "Requires ≥ 2 hours"}</div>
            </div>

            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                Highest Observed
              </div>
              <div className="mt-1 text-base font-semibold text-slate-900">
                {highest ? highest.uncalibrated_model_score.toFixed(4) : "—"}
              </div>
              <div className="text-[11px] text-slate-500">
                {highest ? `ICULOS ${highest.iculos}` : "Unavailable"}
              </div>
            </div>
          </div>

          {/* Recharts Trajectory */}
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={sorted} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="iculos"
                  tick={{ fontSize: 12, fill: "#64748b" }}
                  label={{
                    value: "ICU Hour (ICULOS)",
                    position: "insideBottom",
                    offset: -4,
                    fontSize: 11,
                    fill: "#64748b",
                  }}
                />
                <YAxis
                  domain={[0, 1]}
                  tick={{ fontSize: 12, fill: "#64748b" }}
                  label={{
                    value: "Uncalibrated model score (0–1)",
                    angle: -90,
                    position: "insideLeft",
                    fontSize: 11,
                    fill: "#64748b",
                  }}
                />
                <Tooltip
                  formatter={(value) =>
                    value === null || value === undefined
                      ? ["Unavailable", "Uncalibrated model score"]
                      : [Number(value).toFixed(4), "Uncalibrated model score (0–1)"]
                  }
                  labelFormatter={(label) => `ICU Hour ${label}`}
                  contentStyle={{
                    fontSize: "12px",
                    borderRadius: "8px",
                    borderColor: "#cbd5e1",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="uncalibrated_model_score"
                  stroke="#0f172a"
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  );
}
