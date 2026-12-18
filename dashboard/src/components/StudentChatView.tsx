import { useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Clock,
  Loader2,
  MessageSquarePlus,
  Send,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  ps7Ask,
  ps7ConversationDetail,
  ps7Conversations,
  ps7Courses,
  type PS7AskResponse,
  type PS7ConversationSummary,
  type PS7Course,
  type PS7User,
} from "../ps7Api";
import { ClaimInspector } from "./ClaimInspector";
import { HighlightedAnswer } from "./HighlightedAnswer";
import { TrustBadge } from "./TrustBadge";

const SAMPLE_QUESTIONS = [
  "Who created Python and when was it first released?",
  "What is the minimum attendance required for university exams?",
  "Explain binary search time complexity and stack LIFO principle.",
  "What is the hostel Wi-Fi speed limit on campus?",
];

export function StudentChatView({ user }: { user: PS7User }) {
  const [courses, setCourses] = useState<PS7Course[]>([]);
  const [courseCode, setCourseCode] = useState("");
  const [conversations, setConversations] = useState<PS7ConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | undefined>(undefined);
  const [messages, setMessages] = useState<PS7AskResponse[]>([]);
  const [question, setQuestion] = useState("");
  const [simulateHallucination, setSimulateHallucination] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedClaim, setSelectedClaim] = useState<{ msgId: string; claimId: string } | null>(null);

  const loadSidebar = () => {
    ps7Courses().then((r) => setCourses(r.courses)).catch(() => {});
    ps7Conversations().then((r) => setConversations(r.conversations)).catch(() => {});
  };

  useEffect(() => {
    loadSidebar();
  }, []);

  const openConversation = async (convId: string) => {
    setActiveConvId(convId);
    setSelectedClaim(null);
    try {
      const res = await ps7ConversationDetail(convId);
      setMessages(res.messages);
    } catch {
      setMessages([]);
    }
  };

  const startNewChat = () => {
    setActiveConvId(undefined);
    setMessages([]);
    setSelectedClaim(null);
    setError(null);
  };

  const handleAsk = async (qOverride?: string) => {
    const q = (qOverride ?? question).trim();
    if (!q || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await ps7Ask({
        question: q,
        course_code: courseCode || undefined,
        conversation_id: activeConvId,
        simulate_hallucination: simulateHallucination,
      });
      setActiveConvId(res.conversation_id);
      setMessages((prev) => [...prev, res]);
      setQuestion("");
      if (res.verification?.claims?.length) {
        setSelectedClaim({ msgId: res.message_id, claimId: res.verification.claims[0].claim_id });
      }
      loadSidebar();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to query PS7 backend.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
      {/* Sidebar: Conversations & Course Scope */}
      <aside className="lg:col-span-3 space-y-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div className="text-xs font-bold text-scholar-900">Student Assistant</div>
            <button
              type="button"
              onClick={startNewChat}
              className="inline-flex items-center gap-1 text-[11px] font-semibold text-scholar-700 hover:bg-scholar-50 rounded-md px-2 py-1"
            >
              <MessageSquarePlus className="h-3.5 w-3.5" /> New
            </button>
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-500 mb-1">Course Filter</label>
            <select
              value={courseCode}
              onChange={(e) => setCourseCode(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white"
            >
              <option value="">All Academic Courses</option>
              {courses.map((c) => (
                <option key={c.course_code} value={c.course_code}>
                  {c.course_code} — {c.course_name} ({c.chunk_count})
                </option>
              ))}
            </select>
          </div>
          <label className="flex items-start gap-2 rounded-lg border border-orange-200 bg-orange-50/70 p-2.5 cursor-pointer">
            <input
              type="checkbox"
              checked={simulateHallucination}
              onChange={(e) => setSimulateHallucination(e.target.checked)}
              className="mt-0.5 accent-orange-600"
            />
            <span className="text-[11px] text-orange-900 leading-snug">
              <strong>Demo: Simulate Hallucination</strong>
              <span className="block text-orange-700/90">
                Drifts answer/citation so judges watch PS2 catch it live!
              </span>
            </span>
          </label>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-bold text-scholar-900 mb-2">
            Conversation History ({conversations.length})
          </div>
          {conversations.length === 0 ? (
            <p className="text-[11px] text-slate-400">No conversations yet.</p>
          ) : (
            <div className="space-y-1.5 max-h-72 overflow-y-auto">
              {conversations.map((c) => (
                <button
                  key={c.conversation_id}
                  type="button"
                  onClick={() => openConversation(c.conversation_id)}
                  className={`w-full text-left rounded-lg px-2.5 py-2 text-xs transition-colors ${
                    activeConvId === c.conversation_id
                      ? "bg-scholar-900 text-white"
                      : "hover:bg-slate-100 text-slate-700"
                  }`}
                >
                  <div className="font-medium truncate">{c.title}</div>
                  <div className={`text-[10px] ${activeConvId === c.conversation_id ? "text-teal-200" : "text-slate-400"}`}>
                    {c.course_code || "All"} · {c.message_count} turn(s)
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </aside>

      {/* Main Chat Canvas */}
      <section className="lg:col-span-9 flex flex-col gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm min-h-[420px] max-h-[680px] overflow-y-auto space-y-5">
          {messages.length === 0 ? (
            <div className="py-10 text-center space-y-4">
              <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-scholar-100 text-scholar-700">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-scholar-900">
                  Welcome, {user.name.split(" ")[0]} — Ask. Verify. Trust.
                </h3>
                <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                  Every question retrieves institutional evidence via <strong>FAISS + BM25 hybrid search</strong>, generates a cited answer, and is <strong>automatically audited by PS2 DeBERTa-v3 NLI</strong> before delivery.
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-w-2xl mx-auto">
                {SAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleAsk(q)}
                    className="rounded-lg border border-slate-200 hover:border-scholar-500 hover:bg-scholar-50 px-3 py-2 text-left text-xs text-slate-700 transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => {
              const ver = m.verification;
              const isSelectedMsg = selectedClaim?.msgId === m.message_id;
              const activeClaim = isSelectedMsg
                ? ver?.claims?.find((c) => c.claim_id === selectedClaim?.claimId) ?? null
                : null;
              return (
                <div key={m.message_id} className="space-y-3 border-b border-slate-100 pb-5 last:border-0">
                  {/* User Bubble */}
                  <div className="flex justify-end">
                    <div className="max-w-xl rounded-2xl rounded-tr-sm bg-scholar-900 text-white px-4 py-2.5 text-sm shadow-sm">
                      {m.question}
                    </div>
                  </div>

                  {/* Verified Assistant Card */}
                  <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <TrustBadge verdict={m.trust_verdict} size="md" />
                        {m.reliability_score !== null && (
                          <span className="text-xs font-bold text-scholar-900 bg-white border border-slate-200 px-2.5 py-0.5 rounded-full">
                            Reliability: {m.reliability_score.toFixed(1)}/100
                          </span>
                        )}
                        {m.hallucination_risk !== null && (
                          <span className="text-xs font-medium text-slate-600 bg-white border border-slate-200 px-2.5 py-0.5 rounded-full">
                            Risk: {(m.hallucination_risk * 100).toFixed(1)}%
                          </span>
                        )}
                        {m.generator_mode === "demo_hallucination_simulation" && (
                          <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase bg-orange-100 text-orange-800 border border-orange-300 px-2 py-0.5 rounded-full">
                            <ShieldAlert className="h-3 w-3" /> Demo Simulation
                          </span>
                        )}
                      </div>
                      {m.pipeline_timings_ms && (
                        <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
                          <Clock className="h-3 w-3" />
                          {m.pipeline_timings_ms.total.toFixed(0)} ms (FAISS {m.pipeline_timings_ms.retrieval_faiss_bm25.toFixed(0)} · PS2 {m.pipeline_timings_ms.ps2_verification.toFixed(0)})
                        </span>
                      )}
                    </div>

                    {/* Highlighted Answer */}
                    {ver && ver.claims?.length > 0 ? (
                      <HighlightedAnswer
                        originalAnswer={ver.original_answer || m.answer}
                        claims={ver.claims}
                        selectedClaimId={isSelectedMsg ? selectedClaim?.claimId ?? null : null}
                        onSelectClaim={(cid) => setSelectedClaim({ msgId: m.message_id, claimId: cid })}
                      />
                    ) : (
                      <p className="text-sm text-slate-800 leading-relaxed bg-white p-3 rounded-xl border border-slate-200">
                        {m.answer}
                      </p>
                    )}

                    {/* Inline Citations Strip */}
                    {m.citations?.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                        <span className="font-semibold text-slate-600 inline-flex items-center gap-1">
                          <BookOpen className="h-3 w-3 text-scholar-600" /> Sources:
                        </span>
                        {m.citations.map((c, idx) => (
                          <span
                            key={idx}
                            className="bg-white border border-slate-200 rounded-md px-2 py-0.5 text-slate-700"
                          >
                            <code className="font-bold text-scholar-700">{c.marker}</code> {c.document_title}
                            {c.page_number != null ? ` (p.${c.page_number})` : ""}
                          </span>
                        ))}
                      </div>
                    )}

                    {/* Overall PS2 Explanation */}
                    {ver?.overall_explanation && (
                      <p className="text-xs text-slate-600 italic">{ver.overall_explanation}</p>
                    )}

                    {/* Expandable Claim Inspector */}
                    {activeClaim && (
                      <ClaimInspector
                        claim={activeClaim}
                        evidenceItems={ver.supporting_evidence || []}
                      />
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Input Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleAsk();
          }}
          className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm flex flex-col gap-2"
        >
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs text-red-800 flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" /> {error}
            </div>
          )}
          <div className="flex gap-2">
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask any academic question (e.g., attendance policy, Python, algorithms, DBMS)..."
              className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-scholar-500 outline-none"
            />
            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="inline-flex items-center gap-2 rounded-lg bg-scholar-900 hover:bg-scholar-800 disabled:bg-slate-400 text-white text-sm font-semibold px-4 py-2.5"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              Ask
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
