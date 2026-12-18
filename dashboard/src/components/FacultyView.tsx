import { useEffect, useState } from "react";
import { Check, Flag, Loader2, Trash2, Upload } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  ps7Courses,
  ps7DeleteDocument,
  ps7Documents,
  ps7FacultyAudits,
  ps7ReviewAudit,
  ps7UploadDocument,
  type PS7Analytics,
  type PS7AuditRow,
  type PS7Course,
  type PS7Document,
} from "../ps7Api";
import { TrustBadge } from "./TrustBadge";

const VERDICT_COLORS: Record<string, string> = {
  Trustworthy: "#10b981",
  "Partially Reliable": "#0d9488",
  Unverifiable: "#f59e0b",
  Misleading: "#f97316",
  Fabricated: "#ef4444",
  "Verification unavailable": "#64748b",
};

export function FacultyView() {
  const [courses, setCourses] = useState<PS7Course[]>([]);
  const [docs, setDocs] = useState<PS7Document[]>([]);
  const [audits, setAudits] = useState<PS7AuditRow[]>([]);
  const [analytics, setAnalytics] = useState<PS7Analytics | null>(null);
  const [courseCode, setCourseCode] = useState("CS101");
  const [docTitle, setDocTitle] = useState("");
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = () => {
    ps7Courses().then((r) => setCourses(r.courses)).catch(() => {});
    ps7Documents().then((r) => setDocs(r.documents)).catch(() => {});
    ps7FacultyAudits()
      .then((r) => {
        setAudits(r.audits);
        setAnalytics(r.analytics);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setNotice(null);
    try {
      const res = await ps7UploadDocument(file, courseCode, docTitle);
      setNotice(`Indexed "${file.name}" into FAISS + BM25 (${JSON.stringify(res)})`);
      setDocTitle("");
      loadAll();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDelete = async (docId: string) => {
    try {
      await ps7DeleteDocument(docId);
      loadAll();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Delete failed.");
    }
  };

  const handleReview = async (msgId: string, status: string) => {
    await ps7ReviewAudit(msgId, status, `Marked '${status}' by faculty during audit.`);
    loadAll();
  };

  const verdictData = Object.entries(analytics?.verdict_distribution || {}).map(([name, val]) => ({
    name,
    val,
    color: VERDICT_COLORS[name] || "#0f766e",
  }));

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-[11px] uppercase text-slate-500">Knowledge Base Docs</div>
          <div className="text-2xl font-extrabold text-scholar-900 mt-1">{analytics?.total_documents ?? docs.length}</div>
          <div className="text-[11px] text-slate-500">{analytics?.total_chunks ?? 0} FAISS chunks indexed</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-[11px] uppercase text-slate-500">Student Queries</div>
          <div className="text-2xl font-extrabold text-scholar-900 mt-1">{analytics?.total_queries ?? 0}</div>
          <div className="text-[11px] text-slate-500">Avg latency: {analytics?.average_total_latency_ms ?? "—"} ms</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-[11px] uppercase text-slate-500">Avg Reliability</div>
          <div className="text-2xl font-extrabold text-emerald-700 mt-1">
            {analytics?.average_reliability_score != null ? `${analytics.average_reliability_score}` : "—"}
          </div>
          <div className="text-[11px] text-slate-500">Out of 100</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-[11px] uppercase text-slate-500">Needs Faculty Review</div>
          <div className="text-2xl font-extrabold text-orange-600 mt-1">{analytics?.needs_faculty_review ?? 0}</div>
          <div className="text-[11px] text-slate-500">Flagged / unverified answers</div>
        </div>
      </div>

      {/* Document Upload + Verdict Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <h3 className="text-sm font-bold text-scholar-900">Upload Academic Material → FAISS + BM25 Index</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <select
              value={courseCode}
              onChange={(e) => setCourseCode(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              {courses.map((c) => (
                <option key={c.course_code} value={c.course_code}>
                  {c.course_code} — {c.course_name}
                </option>
              ))}
            </select>
            <input
              value={docTitle}
              onChange={(e) => setDocTitle(e.target.value)}
              placeholder="Optional Document Title"
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-scholar-600/40 bg-scholar-50 hover:bg-scholar-100 p-5 cursor-pointer transition-colors">
            {uploading ? (
              <Loader2 className="h-5 w-5 animate-spin text-scholar-700" />
            ) : (
              <Upload className="h-5 w-5 text-scholar-700 mb-1" />
            )}
            <span className="text-xs font-semibold text-scholar-900">
              Click to upload PDF, TXT, or MD
            </span>
            <span className="text-[11px] text-slate-500">Auto-extracted with PyMuPDF &amp; indexed live</span>
            <input type="file" accept=".pdf,.txt,.md" className="hidden" onChange={handleUpload} />
          </label>
          {notice && <p className="text-[11px] text-scholar-800 bg-scholar-50 rounded px-2.5 py-1.5 border border-scholar-200 break-all">{notice}</p>}
        </div>

        <div className="lg:col-span-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-bold text-scholar-900 mb-3">Answer Trust Distribution</h3>
          {verdictData.length === 0 ? (
            <p className="text-xs text-slate-400 py-14 text-center">No student queries audited yet.</p>
          ) : (
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={verdictData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#475569" }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#475569" }} />
                  <Tooltip />
                  <Bar dataKey="val" radius={[6, 6, 0, 0]}>
                    {verdictData.map((d, i) => (
                      <Cell key={i} fill={d.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Citation Audit Queue */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h3 className="text-sm font-bold text-scholar-900">Citation &amp; Hallucination Audit Trail</h3>
        {audits.length === 0 ? (
          <p className="text-xs text-slate-500">Ask a question in the Student AI Chat tab to populate the audit trail.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                <tr>
                  <th className="p-2 text-left">Question</th>
                  <th className="p-2 text-left">Verdict</th>
                  <th className="p-2 text-right">Score</th>
                  <th className="p-2 text-left">Status</th>
                  <th className="p-2 text-right">Faculty Action</th>
                </tr>
              </thead>
              <tbody>
                {audits.map((a) => (
                  <tr key={a.message_id} className="border-b border-slate-100">
                    <td className="p-2 max-w-xs">
                      <div className="font-medium text-slate-800 truncate">{a.question}</div>
                      <div className="text-[10px] text-slate-400">{a.course_code || "All"} · {a.user_name}</div>
                    </td>
                    <td className="p-2"><TrustBadge verdict={a.trust_verdict} size="sm" /></td>
                    <td className="p-2 text-right font-semibold">{a.reliability_score ?? "—"}</td>
                    <td className="p-2 capitalize text-slate-600">{a.faculty_status.replace("_", " ")}</td>
                    <td className="p-2 text-right whitespace-nowrap space-x-1">
                      <button
                        type="button"
                        onClick={() => handleReview(a.message_id, "approved")}
                        className="inline-flex items-center gap-1 rounded bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border border-emerald-200 px-2 py-1 text-[10px] font-semibold"
                      >
                        <Check className="h-3 w-3" /> Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => handleReview(a.message_id, "flagged")}
                        className="inline-flex items-center gap-1 rounded bg-orange-50 hover:bg-orange-100 text-orange-800 border border-orange-200 px-2 py-1 text-[10px] font-semibold"
                      >
                        <Flag className="h-3 w-3" /> Flag
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Document Inventory */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h3 className="text-sm font-bold text-scholar-900">Indexed Course Documents ({docs.length})</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="p-2 text-left">Doc ID</th>
                <th className="p-2 text-left">Title</th>
                <th className="p-2 text-left">Course</th>
                <th className="p-2 text-right">Chunks</th>
                <th className="p-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.document_id} className="border-b border-slate-100">
                  <td className="p-2 font-mono text-[11px]">{d.document_id}</td>
                  <td className="p-2 font-medium text-slate-800">{d.document_title}</td>
                  <td className="p-2">{d.course_code}</td>
                  <td className="p-2 text-right">{d.chunk_count}</td>
                  <td className="p-2 text-right">
                    <button
                      type="button"
                      onClick={() => handleDelete(d.document_id)}
                      className="text-slate-400 hover:text-red-600"
                      title="Delete document"
                    >
                      <Trash2 className="h-3.5 w-3.5 inline" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
