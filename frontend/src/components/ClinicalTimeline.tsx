import { useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ObservationRecord } from "../api/client";

export interface VitalConfig {
  key: keyof ObservationRecord;
  label: string;
  unit: string;
  color: string;
}

export const VITAL_CONFIGS: VitalConfig[] = [
  { key: "HR", label: "Heart Rate", unit: "bpm", color: "#0f172a" },
  { key: "O2Sat", label: "Oxygen Saturation", unit: "%", color: "#0284c7" },
  { key: "Temp", label: "Temperature", unit: "°C", color: "#d97706" },
  { key: "SBP", label: "Systolic BP", unit: "mmHg", color: "#dc2626" },
  { key: "DBP", label: "Diastolic BP", unit: "mmHg", color: "#7c3aed" },
  { key: "Resp", label: "Respiratory Rate", unit: "breaths/min", color: "#059669" },
];

interface ClinicalTimelineProps {
  observations: ObservationRecord[];
}

export function ClinicalTimeline({ observations }: ClinicalTimelineProps) {
  const [selectedKey, setSelectedKey] = useState<string>("HR");
  const activeVital = VITAL_CONFIGS.find((v) => v.key === selectedKey) ?? VITAL_CONFIGS[0];

  const sorted = [...observations].sort((a, b) => a.ICULOS - b.ICULOS);
  const availableCount = sorted.filter(
    (o) => o[activeVital.key] !== null && o[activeVital.key] !== undefined
  ).length;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            Historical Measurement Timeline
          </h2>
          <p className="text-xs text-slate-500">
            {activeVital.label} ({activeVital.unit}) across ICU hours — missing values are
            preserved as gaps.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Vital sign selector">
          {VITAL_CONFIGS.map((v) => {
            const isSelected = v.key === activeVital.key;
            return (
              <button
                key={String(v.key)}
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => setSelectedKey(String(v.key))}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                  isSelected
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {String(v.key)}
              </button>
            );
          })}
        </div>
      </div>

      {sorted.length === 0 ? (
        <div className="h-56 flex items-center justify-center rounded-lg border border-dashed border-slate-200 text-sm text-slate-500">
          No observations recorded yet.
        </div>
      ) : availableCount === 0 ? (
        <div className="h-56 flex items-center justify-center rounded-lg border border-dashed border-slate-200 text-sm text-slate-500">
          No {activeVital.label} ({String(activeVital.key)}) measurements recorded for this
          patient.
        </div>
      ) : (
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={sorted} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="ICULOS"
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
                tick={{ fontSize: 12, fill: "#64748b" }}
                domain={["auto", "auto"]}
                label={{
                  value: activeVital.unit,
                  angle: -90,
                  position: "insideLeft",
                  fontSize: 11,
                  fill: "#64748b",
                }}
              />
              <Tooltip
                formatter={(value) =>
                  value === null || value === undefined
                    ? ["Missing", activeVital.label]
                    : [`${value} ${activeVital.unit}`, activeVital.label]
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
                dataKey={String(activeVital.key)}
                stroke={activeVital.color}
                strokeWidth={2}
                dot={{ r: 3.5 }}
                activeDot={{ r: 5 }}
                connectNulls={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
