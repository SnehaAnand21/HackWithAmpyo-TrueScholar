import { BookOpen, FileWarning, Info, Layers } from "lucide-react";
import type { SharedClaimItem, SupportingEvidenceItem } from "../types";
import { CLAIM_VERDICT_META } from "./TrustBadge";

interface Props {
  claim: SharedClaimItem | null;
  evidenceItems: SupportingEvidenceItem[];
}

function ProbBar({ label, value, color }: { label: string; value: number; color: string }) {
  const pct = Math.round(value * 100);
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="font-medium text-slate-700">{label}</span>
        <span className="font-semibold text-slate-900">{pct}%</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
        <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export function ClaimInspector({ claim, evidenceItems }: Props) {
  if (!claim) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white/70 p-8 text-center text-sm text-slate-500">
        Click any highlighted claim span above to inspect its NLI probability distribution,
        semantic similarity, source excerpt, and grounded explanation.
      </div>
    );
  }

  const meta = CLAIM_VERDICT_META[claim.verdict] || CLAIM_VERDICT_META.not_applicable;
  const linked = evidenceItems.filter((e) => e.claim_id === claim.claim_id);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono font-semibold text-scholar-700 bg-scholar-100 px-2 py-0.5 rounded">
              {claim.claim_id}
            </span>
            <span className={`text-xs font-semibold border rounded-full px-2.5 py-0.5 ${meta.badge}`}>
              {meta.label}
            </span>
            <span className="text-xs text-slate-500 capitalize">
              {claim.statement_type}
            </span>
            {claim.requires_multi_evidence && (
              <span className="inline-flex items-center gap-1 text-[11px] bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-full px-2 py-0.5">
                <Layers className="h-3 w-3" /> Multi-evidence
              </span>
            )}
          </div>
          <p className="mt-2 text-sm font-medium text-slate-900">“{claim.text}”</p>
        </div>
        {claim.is_verifiable && (
          <div className="text-right">
            <div className="text-[11px] uppercase tracking-wide text-slate-400">Support Score</div>
            <div className="text-xl font-bold text-scholar-900">{claim.support_score.toFixed(1)}</div>
          </div>
        )}
      </div>

      {/* Grounded Explanation */}
      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-sm text-slate-700">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-scholar-800 mb-1">
          <Info className="h-3.5 w-3.5" /> Evidence-Grounded Explanation
        </div>
        <p>{claim.explanation}</p>
        {claim.recommendation && (
          <p className="mt-2 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded px-2.5 py-1.5 flex items-start gap-1.5">
            <FileWarning className="h-3.5 w-3.5 mt-0.5 shrink-0" />
            <span>{claim.recommendation}</span>
          </p>
        )}
      </div>

      {/* NLI Distribution vs Semantic Similarity */}
      {claim.nli_result && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-1">
          <div className="rounded-lg border border-slate-200 p-3 space-y-2.5">
            <div className="text-xs font-semibold text-slate-800">
              DeBERTa-v3 NLI Distribution
              <span className="ml-1.5 font-normal text-slate-500">
                (pred: <strong className="capitalize">{claim.nli_result.predicted_label}</strong>)
              </span>
            </div>
            <ProbBar label="Entailment (Support)" value={claim.nli_result.entailment} color="bg-emerald-500" />
            <ProbBar label="Neutral (Insufficient)" value={claim.nli_result.neutral} color="bg-amber-400" />
            <ProbBar label="Contradiction (Conflict)" value={claim.nli_result.contradiction} color="bg-red-500" />
          </div>
          <div className="rounded-lg border border-slate-200 p-3 space-y-2.5">
            <div className="text-xs font-semibold text-slate-800">
              Retrieval &amp; Detection Signals
            </div>
            <ProbBar
              label="MiniLM Semantic Similarity (Relevance ≠ Proof)"
              value={claim.semantic_similarity ?? 0}
              color="bg-teal-500"
            />
            <ProbBar
              label="NLI Model Confidence (Not Truth Prob.)"
              value={claim.model_confidence ?? 0}
              color="bg-indigo-500"
            />
            <div className="text-[11px] text-slate-500 pt-1">
              Detection basis: <code className="bg-slate-100 px-1.5 py-0.5 rounded">{claim.detection_basis}</code>
            </div>
          </div>
        </div>
      )}

      {/* Traceable Source Evidence Excerpts */}
      {linked.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
            <BookOpen className="h-3.5 w-3.5 text-scholar-600" /> Retrieved Academic Evidence ({linked.length})
          </div>
          {linked.map((ev) => (
            <div
              key={`${ev.claim_id}-${ev.passage_id}`}
              className={`rounded-lg border p-3 text-xs space-y-1.5 ${
                ev.relation === "supporting"
                  ? "border-emerald-200 bg-emerald-50/40"
                  : ev.relation === "contradicting"
                  ? "border-red-200 bg-red-50/40"
                  : "border-slate-200 bg-slate-50/60"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="font-semibold text-slate-800">
                  {ev.document_title}{" "}
                  {ev.page_number != null && (
                    <span className="font-normal text-slate-500">· p. {ev.page_number}</span>
                  )}
                  <span className="ml-1.5 font-mono text-[10px] text-slate-500">[{ev.passage_id}]</span>
                </div>
                <span className="uppercase font-semibold text-[10px] tracking-wide px-2 py-0.5 rounded-full bg-white border border-slate-200">
                  {ev.relation} · sim {ev.semantic_similarity.toFixed(2)}
                </span>
              </div>
              <p className="text-slate-700 leading-relaxed italic">“{ev.excerpt}”</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
