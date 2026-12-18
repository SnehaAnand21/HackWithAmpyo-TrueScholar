import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FilePlus2,
  GitCompareArrows,
  Loader2,
  Plus,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import { fetchDemoScenarios, uploadDocument, verifyAnswer } from "../api";
import type { DemoScenario, EvidencePassage, SharedVerifyResponse } from "../types";
import { ClaimInspector } from "./ClaimInspector";
import { HighlightedAnswer } from "./HighlightedAnswer";
import { ScoreFormulaCard } from "./ScoreFormulaCard";
import { TrustBadge } from "./TrustBadge";

export function VerifyLab() {
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [passages, setPassages] = useState<EvidencePassage[]>([]);
  const [result, setResult] = useState<SharedVerifyResponse | null>(null);
  const [selectedClaimId, setSelectedClaimId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDemoScenarios()
      .then((d) => {
        setScenarios(d.scenarios);
        if (d.scenarios.length > 0) {
          const s = d.scenarios[0];
          setQuestion(s.question);
          setAnswer(s.generated_answer);
          setPassages(s.evidence_passages);
        }
      })
      .catch(() => {});
  }, []);

  const loadScenario = (s: DemoScenario) => {
    setQuestion(s.question);
    setAnswer(s.generated_answer);
    setPassages(s.evidence_passages);
    setResult(null);
    setSelectedClaimId(null);
    setError(null);
  };

  const addPassage = () => {
    const idx = passages.length + 1;
    setPassages([
      ...passages,
      {
        passage_id: `PAS-${idx}`,
        document_id: `DOC-${idx}`,
        document_title: `Academic Source #${idx}`,
        page_number: 1,
        text: "",
      },
    ]);
  };

  const updatePassage = (i: number, field: keyof EvidencePassage, value: string | number) => {
    setPassages(passages.map((p, idx) => (idx === i ? { ...p, [field]: value } : p)));
  };

  const removePassage = (i: number) => {
    setPassages(passages.filter((_, idx) => idx !== i));
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const res = await uploadDocument(file, false);
      setPassages((prev) => [...prev, ...res.passages.slice(0, 6)]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to parse uploaded document.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleVerify = async () => {
    setLoading(true);
    setError(null);
    try {
      const cleaned = passages.filter((p) => p.text.trim().length > 0);
      const res = await verifyAnswer({
        question: question.trim() || "Verify this AI-generated answer.",
        generated_answer: answer,
        evidence_passages: cleaned,
      });
      setResult(res);
      setSelectedClaimId(res.claims[0]?.claim_id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  const selectedClaim = result?.claims.find((c) => c.claim_id === selectedClaimId) ?? null;

  return (
    <div className="space-y-6">
      {/* Demo Scenario Pills */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-scholar-700 mb-3">
          <Sparkles className="h-3.5 w-3.5" /> Final Round Live Demo Scenarios
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {scenarios.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => loadScenario(s)}
              className="text-left rounded-lg border border-slate-200 hover:border-scholar-500 hover:bg-scholar-50 px-3 py-2 transition-all"
            >
              <div className="text-xs font-semibold text-scholar-900">{s.title}</div>
              <div className="text-[11px] text-slate-500 mt-0.5 line-clamp-1">{s.description}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Input Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-scholar-900">1. Question &amp; AI-Generated Answer</h2>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              Student Question
            </label>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g., Who created Python and when was it first released?"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-scholar-500 focus:ring-2 focus:ring-scholar-500/20 outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">
              AI-Generated Answer (to verify before delivery)
            </label>
            <textarea
              rows={5}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Paste any AI-generated response here..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm leading-relaxed focus:border-scholar-500 focus:ring-2 focus:ring-scholar-500/20 outline-none"
            />
          </div>

          <button
            type="button"
            onClick={handleVerify}
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-scholar-900 hover:bg-scholar-800 disabled:bg-slate-400 text-white font-semibold text-sm px-4 py-2.5 shadow-sm transition-colors"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Running MiniLM + DeBERTa-v3 NLI...
              </>
            ) : (
              <>
                <ShieldCheck className="h-4 w-4 text-scholar-500" /> Verify Answer Reliability
              </>
            )}
          </button>

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800 flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
        </div>

        {/* Evidence Passages Panel */}
        <div className="lg:col-span-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-scholar-900">
              2. Retrieved Academic Evidence ({passages.length})
            </h2>
            <div className="flex items-center gap-2">
              <label className="cursor-pointer inline-flex items-center gap-1 rounded-lg border border-scholar-600/30 bg-scholar-50 hover:bg-scholar-100 text-scholar-800 text-xs font-medium px-2.5 py-1.5 transition-colors">
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
                Upload PDF/TXT
                <input
                  type="file"
                  accept=".pdf,.txt,.md"
                  className="hidden"
                  onChange={handleFileUpload}
                />
              </label>
              <button
                type="button"
                onClick={addPassage}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 hover:bg-slate-50 text-slate-700 text-xs font-medium px-2.5 py-1.5"
              >
                <Plus className="h-3.5 w-3.5" /> Add Passage
              </button>
            </div>
          </div>

          <div className="max-h-72 overflow-y-auto space-y-2.5 pr-1">
            {passages.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500">
                <FilePlus2 className="h-5 w-5 mx-auto mb-1 text-slate-400" />
                No evidence passages provided. Verification will honestly classify factual claims as <strong>Unverifiable</strong>.
              </div>
            ) : (
              passages.map((p, idx) => (
                <div key={`${p.passage_id}-${idx}`} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 space-y-2">
                  <div className="grid grid-cols-12 gap-2 items-center">
                    <input
                      value={p.document_title}
                      onChange={(e) => updatePassage(idx, "document_title", e.target.value)}
                      placeholder="Document Title"
                      className="col-span-6 rounded border border-slate-300 bg-white px-2 py-1 text-xs font-medium"
                    />
                    <input
                      value={p.passage_id}
                      onChange={(e) => updatePassage(idx, "passage_id", e.target.value)}
                      placeholder="ID"
                      className="col-span-3 rounded border border-slate-300 bg-white px-2 py-1 text-xs font-mono"
                    />
                    <input
                      type="number"
                      min={0}
                      value={p.page_number ?? ""}
                      onChange={(e) => updatePassage(idx, "page_number", Number(e.target.value) || 0)}
                      placeholder="p."
                      className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => removePassage(idx)}
                      className="col-span-1 flex justify-end text-slate-400 hover:text-red-600"
                      title="Remove passage"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <textarea
                    rows={2}
                    value={p.text}
                    onChange={(e) => updatePassage(idx, "text", e.target.value)}
                    placeholder="Evidence passage text..."
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 text-xs leading-relaxed"
                  />
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Verification Results */}
      {result && (
        <div className="space-y-5">
          {/* Top Metrics Banner */}
          <div className="rounded-2xl bg-scholar-900 text-white p-6 shadow-md">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-3">
                  <TrustBadge verdict={result.trust_verdict} size="lg" />
                  <span className="text-xs font-mono text-teal-300/90 bg-white/10 px-2.5 py-1 rounded-full">
                    {result.verification_id}
                  </span>
                  <span className="inline-flex items-center gap-1 text-xs text-teal-200">
                    <Clock className="h-3.5 w-3.5" /> {result.processing_time_ms.toFixed(0)} ms
                    {result.within_latency_budget ? " (✓ <10s SLA)" : " (⚠ >10s SLA)"}
                  </span>
                </div>
                <p className="text-sm text-teal-50/90 max-w-3xl leading-relaxed">
                  {result.overall_explanation}
                </p>
              </div>
              <div className="flex items-center gap-6">
                <div className="text-center">
                  <div className="text-[11px] uppercase tracking-wide text-teal-300">Reliability Score</div>
                  <div className="text-4xl font-extrabold text-white">
                    {result.reliability_score !== null ? result.reliability_score.toFixed(1) : "—"}
                    {result.reliability_score !== null && (
                      <span className="text-base font-medium text-teal-300">/100</span>
                    )}
                  </div>
                </div>
                <div className="h-12 w-px bg-white/15" />
                <div className="text-center">
                  <div className="text-[11px] uppercase tracking-wide text-teal-300">Hallucination Risk</div>
                  <div className="text-3xl font-extrabold text-white">
                    {result.hallucination_risk_details.risk_percentage !== null
                      ? `${result.hallucination_risk_details.risk_percentage.toFixed(1)}%`
                      : "—"}
                  </div>
                  <div className="text-[11px] font-medium text-amber-300">
                    {result.hallucination_risk_details.risk_category}
                  </div>
                </div>
              </div>
            </div>

            {result.recommendations.length > 0 && (
              <div className="mt-4 pt-4 border-t border-white/10 flex flex-wrap gap-2">
                {result.recommendations.map((rec, i) => (
                  <span
                    key={i}
                    className="inline-flex items-center gap-1.5 text-xs bg-white/10 text-teal-50 rounded-lg px-3 py-1.5"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-scholar-500 shrink-0" />
                    {rec}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Highlighted Original Answer + Claim Inspector */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 space-y-5">
              <div>
                <h3 className="text-sm font-bold text-scholar-900 mb-2">
                  Claim-Level Highlighted Answer (Exact Spans Preserved)
                </h3>
                <HighlightedAnswer
                  originalAnswer={result.original_answer}
                  claims={result.claims}
                  selectedClaimId={selectedClaimId}
                  onSelectClaim={setSelectedClaimId}
                />
              </div>

              <ClaimInspector
                claim={selectedClaim}
                evidenceItems={result.supporting_evidence}
              />
            </div>

            <div className="lg:col-span-5 space-y-5">
              <ScoreFormulaCard
                breakdown={result.score_breakdown}
                risk={result.hallucination_risk_details}
              />

              {/* Contradictions Panel */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-scholar-900 inline-flex items-center gap-1.5">
                    <GitCompareArrows className="h-4 w-4 text-orange-600" />
                    Contradiction Analysis ({result.contradictions.length})
                  </h3>
                </div>
                <p className="text-xs text-slate-500">{result.contradiction_summary}</p>
                {result.contradictions.map((c) => (
                  <div
                    key={c.contradiction_id}
                    className={`rounded-lg border p-3 text-xs space-y-1.5 ${
                      c.contradiction_type === "cross_source"
                        ? "border-purple-200 bg-purple-50/50"
                        : "border-red-200 bg-red-50/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-bold text-slate-800">
                        {c.contradiction_id} · {c.contradiction_type === "cross_source" ? "Cross-Source" : c.claim_id}
                      </span>
                      <span className="uppercase text-[10px] font-bold px-2 py-0.5 rounded-full bg-white border border-slate-300">
                        {c.severity} · {Math.round(c.contradiction_score * 100)}%
                      </span>
                    </div>
                    <p className="text-slate-700">{c.explanation}</p>
                    <div className="text-[11px] text-slate-600 italic bg-white/70 rounded p-2 border border-slate-200/70">
                      Source [{c.evidence_id}]: “{c.evidence_excerpt}”
                    </div>
                    {c.conflicting_excerpt && (
                      <div className="text-[11px] text-slate-600 italic bg-white/70 rounded p-2 border border-purple-200/70">
                        Conflicts with [{c.conflicting_evidence_id}]: “{c.conflicting_excerpt}”
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {/* Citation Audit */}
              {result.citation_checks.length > 0 && (
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2.5">
                  <h3 className="text-sm font-bold text-scholar-900">Citation Audit</h3>
                  {result.citation_checks.map((chk, idx) => (
                    <div
                      key={idx}
                      className={`rounded-lg border px-3 py-2 text-xs ${
                        chk.is_valid
                          ? "border-emerald-200 bg-emerald-50/50 text-emerald-900"
                          : "border-rose-300 bg-rose-50 text-rose-900"
                      }`}
                    >
                      <span className="font-mono font-bold mr-2">{chk.marker}</span>
                      <span>{chk.reason}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
