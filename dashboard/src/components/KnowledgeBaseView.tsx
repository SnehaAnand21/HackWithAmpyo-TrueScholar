import { useEffect, useState } from "react";
import { BookOpen, History } from "lucide-react";
import { fetchDashboard, fetchSources } from "../api";
import type { EvidencePassage } from "../types";
import { TrustBadge } from "./TrustBadge";

export function KnowledgeBaseView() {
  const [sources, setSources] = useState<EvidencePassage[]>([]);
  const [logs, setLogs] = useState<
    Array<{
      verification_id: string;
      endpoint: string;
      question: string | null;
      trust_verdict: string;
      reliability_score: number | null;
      contradictions_count: number;
      processing_time_ms: number;
      created_at: string;
    }>
  >([]);

  useEffect(() => {
    fetchSources().then((r) => setSources(r.sources)).catch(() => {});
    fetchDashboard().then((r) => setLogs(r.recent_verifications)).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      {/* Recent Verification Audit Log */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-scholar-900 flex items-center gap-2 mb-3">
          <History className="h-4 w-4 text-scholar-600" /> Verification Audit Log (SQLite Persisted)
        </h3>
        {logs.length === 0 ? (
          <p className="text-xs text-slate-500">No verifications logged yet. Run a check in the Verify Lab!</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="p-2 text-left">ID</th>
                  <th className="p-2 text-left">Endpoint</th>
                  <th className="p-2 text-left">Question</th>
                  <th className="p-2 text-left">Verdict</th>
                  <th className="p-2 text-right">Score</th>
                  <th className="p-2 text-right">Conflicts</th>
                  <th className="p-2 text-right">Latency</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.verification_id} className="border-b border-slate-100">
                    <td className="p-2 font-mono text-[11px]">{l.verification_id}</td>
                    <td className="p-2 font-mono text-[11px] text-slate-500">{l.endpoint}</td>
                    <td className="p-2 max-w-xs truncate">{l.question || "—"}</td>
                    <td className="p-2"><TrustBadge verdict={l.trust_verdict} size="sm" /></td>
                    <td className="p-2 text-right font-semibold">{l.reliability_score ?? "—"}</td>
                    <td className="p-2 text-right">{l.contradictions_count}</td>
                    <td className="p-2 text-right">{l.processing_time_ms.toFixed(0)} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Trusted Academic References */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-scholar-900 flex items-center gap-2 mb-3">
          <BookOpen className="h-4 w-4 text-scholar-600" /> Local Trusted Academic Reference Store ({sources.length} passages)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {sources.map((s) => (
            <div key={s.passage_id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs space-y-1">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-scholar-900">{s.document_title}</span>
                <span className="font-mono text-[10px] bg-white border border-slate-200 px-1.5 py-0.5 rounded">
                  {s.passage_id}{s.page_number != null ? ` · p.${s.page_number}` : ""}
                </span>
              </div>
              <p className="text-slate-600 leading-relaxed">{s.text}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
