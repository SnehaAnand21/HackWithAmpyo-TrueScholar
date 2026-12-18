import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { HallucinationRiskDetails, ScoreBreakdown } from "../types";

export function ScoreFormulaCard({
  breakdown,
  risk,
}: {
  breakdown: ScoreBreakdown;
  risk: HallucinationRiskDetails;
}) {
  const data = [
    { name: "Support", value: breakdown.raw_support_component, color: "#10b981" },
    { name: "Coverage", value: breakdown.coverage_component, color: "#0d9488" },
    { name: "Evidence Str.", value: breakdown.strength_component, color: "#0284c7" },
    { name: "Contra. Pen.", value: -breakdown.contradiction_penalty, color: "#ef4444" },
    { name: "Uncert. Pen.", value: -breakdown.uncertainty_penalty, color: "#f59e0b" },
  ];

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
      <div>
        <h3 className="text-sm font-bold text-scholar-900">Transparent Reliability Score Breakdown</h3>
        <p className="text-xs text-slate-500 mt-0.5">
          Interpretable evidence-based heuristic — not a black-box score.
        </p>
      </div>

      <code className="block rounded-lg bg-scholar-900 text-teal-200 text-[11px] px-3 py-2 overflow-x-auto">
        {breakdown.formula}
      </code>

      <div className="h-44 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#475569" }} />
            <YAxis tick={{ fontSize: 11, fill: "#475569" }} />
            <Tooltip formatter={(val: number) => [`${val > 0 ? "+" : ""}${val.toFixed(1)} pts`, "Contribution"]} />
            <Bar dataKey="value" radius={[6, 6, 0, 0]}>
              {data.map((entry, idx) => (
                <Cell key={idx} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <p className="text-xs text-slate-700 leading-relaxed">{breakdown.explanation}</p>
      <p className="text-[11px] text-slate-500 border-t border-slate-100 pt-2">
        <strong>Hallucination Risk Note:</strong> {risk.explanation}
      </p>
    </div>
  );
}
