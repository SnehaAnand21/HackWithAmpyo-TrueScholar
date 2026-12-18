import { useEffect, useState } from "react";
import { Award, Clock, Info, ShieldAlert } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fetchEvaluation } from "../api";
import type { EvaluationReport } from "../types";

export function BenchmarkView() {
  const [report, setReport] = useState<EvaluationReport | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    fetchEvaluation()
      .then((res) => {
        if (res.available && res.report) setReport(res.report);
        else setMessage(res.message || "No evaluation report available.");
      })
      .catch((e) => setMessage(e.message));
  }, []);

  if (!report) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
        <div className="font-semibold flex items-center gap-2 mb-1">
          <ShieldAlert className="h-4 w-4" /> Benchmark Evaluation Not Yet Run
        </div>
        <p>{message || "Loading evaluation report..."}</p>
      </div>
    );
  }

  const hal = report.hallucination_detection;
  const con = report.contradiction_detection;
  const lat = report.latency_ms;

  const metricCards = [
    { label: "Verdict Accuracy", value: `${(report.overall_accuracy * 100).toFixed(1)}%`, sub: `Macro F1: ${(report.macro_f1 * 100).toFixed(1)}%`, color: "text-emerald-700" },
    { label: "Hallucination F1", value: `${(hal.f1_score * 100).toFixed(1)}%`, sub: `P ${(hal.precision * 100).toFixed(1)}% · R ${(hal.recall * 100).toFixed(1)}%`, color: "text-teal-700" },
    { label: "False-Positive Rate", value: `${(hal.false_positive_rate * 100).toFixed(1)}%`, sub: `Trustworthy flagged: ${(hal.trustworthy_flagged_rate * 100).toFixed(1)}%`, color: "text-scholar-900" },
    { label: "Contradiction Acc.", value: `${(con.accuracy * 100).toFixed(1)}%`, sub: `F1: ${(con.f1_score * 100).toFixed(1)}%`, color: "text-orange-700" },
    { label: "Mean Latency", value: `${lat.mean.toFixed(0)} ms`, sub: `p95: ${lat.p95.toFixed(0)} ms (<10s SLA)`, color: "text-indigo-700" },
  ];

  const barData = [
    { name: "Accuracy", val: +(report.overall_accuracy * 100).toFixed(1), color: "#059669" },
    { name: "Macro F1", val: +(report.macro_f1 * 100).toFixed(1), color: "#0d9488" },
    { name: "Halluc. Prec.", val: +(hal.precision * 100).toFixed(1), color: "#0284c7" },
    { name: "Halluc. Recall", val: +(hal.recall * 100).toFixed(1), color: "#2563eb" },
    { name: "Contra. Acc.", val: +(con.accuracy * 100).toFixed(1), color: "#ea580c" },
  ];

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-xs text-emerald-900 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Award className="h-4 w-4 text-emerald-700" />
          <span>
            <strong>Genuine Measured Benchmark</strong> · Run <code>{report.run_id}</code> on {report.dataset_size} manually reviewed cases using local <code>{report.models.nli_model}</code> &amp; <code>{report.models.embedding_model}</code>.
          </span>
        </div>
        <span className="inline-flex items-center gap-1 font-medium">
          <Clock className="h-3.5 w-3.5" /> {(lat.within_10s_budget_rate * 100).toFixed(0)}% within 10s SLA
        </span>
      </div>

      {/* Headline Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        {metricCards.map((m) => (
          <div key={m.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">{m.label}</div>
            <div className={`text-2xl font-extrabold mt-1 ${m.color}`}>{m.value}</div>
            <div className="text-[11px] text-slate-500 mt-1">{m.sub}</div>
          </div>
        ))}
      </div>

      {/* Chart + Confusion Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-bold text-scholar-900 mb-3">scikit-learn Performance Metrics (%)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barData} margin={{ top: 10, right: 12, left: -12, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip formatter={(v: number) => [`${v}%`, "Score"]} />
                <Bar dataKey="val" radius={[6, 6, 0, 0]}>
                  {barData.map((d, i) => (
                    <Cell key={i} fill={d.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
          <h3 className="text-sm font-bold text-scholar-900 mb-3">Confusion Matrix (Rows = Actual, Cols = Predicted)</h3>
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr>
                <th className="p-2 text-left text-slate-500 font-medium">Actual \ Pred</th>
                {report.labels.map((l) => (
                  <th key={l} className="p-2 text-center text-slate-700 font-semibold">
                    {l.split(" ")[0]}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.labels.map((rowLabel, rIdx) => (
                <tr key={rowLabel} className="border-t border-slate-100">
                  <td className="p-2 font-medium text-slate-700 whitespace-nowrap">{rowLabel}</td>
                  {report.confusion_matrix[rIdx].map((val, cIdx) => {
                    const isDiag = rIdx === cIdx;
                    return (
                      <td
                        key={cIdx}
                        className={`p-2 text-center font-bold rounded ${
                          isDiag && val > 0
                            ? "bg-emerald-100 text-emerald-900"
                            : val > 0
                            ? "bg-red-100 text-red-800"
                            : "text-slate-300"
                        }`}
                      >
                        {val}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mt-4 rounded-lg bg-slate-50 border border-slate-200 p-3 text-[11px] text-slate-600 flex items-start gap-2">
            <Info className="h-4 w-4 shrink-0 text-slate-500 mt-0.5" />
            <span>
              <strong>Calibration Diagnostic:</strong> Brier Score = <code>{report.calibration.brier_score}</code>, ECE = <code>{report.calibration.ece}</code>. Reported strictly as diagnostics on this evaluation set; heuristic scores are not claimed globally calibrated.
            </span>
          </div>
        </div>
      </div>

      {/* Case-level Results */}
      {report.cases && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-bold text-scholar-900 mb-3">
            Per-Case Evaluation Log ({report.cases.length} cases)
          </h3>
          <div className="max-h-72 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="p-2 text-left">ID</th>
                  <th className="p-2 text-left">Category</th>
                  <th className="p-2 text-left">Expected</th>
                  <th className="p-2 text-left">Predicted</th>
                  <th className="p-2 text-right">Score</th>
                  <th className="p-2 text-right">Latency</th>
                  <th className="p-2 text-center">Match</th>
                </tr>
              </thead>
              <tbody>
                {report.cases.map((c) => (
                  <tr key={c.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="p-2 font-mono font-semibold">{c.id}</td>
                    <td className="p-2 text-slate-600">{c.category}</td>
                    <td className="p-2">{c.expected_verdict}</td>
                    <td className="p-2 font-medium">{c.predicted_verdict}</td>
                    <td className="p-2 text-right">{c.reliability_score ?? "—"}</td>
                    <td className="p-2 text-right">{c.processing_time_ms.toFixed(0)} ms</td>
                    <td className="p-2 text-center">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          c.correct ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
                        }`}
                      >
                        {c.correct ? "PASS" : "MISS"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
