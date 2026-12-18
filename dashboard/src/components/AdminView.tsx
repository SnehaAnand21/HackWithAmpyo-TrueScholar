import { useEffect, useState } from "react";
import { Database, ShieldCheck, Users } from "lucide-react";
import { ps7AdminOverview, ps7UpdateUserRole, type PS7Analytics, type PS7Document, type PS7User } from "../ps7Api";

export function AdminView() {
  const [data, setData] = useState<{
    analytics: PS7Analytics;
    ps2_health: { status: string; models_available: boolean; memory_usage_mb?: number };
    ps7_index: { faiss_chunks_indexed: number; embedding_model: string; llm_backend: string; offline_mode: boolean };
    users: PS7User[];
    documents: PS7Document[];
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    ps7AdminOverview()
      .then((res) => {
        setData(res);
        setError(null);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load admin overview."));
  };

  useEffect(() => {
    load();
  }, []);

  const handleRoleChange = async (userId: string, role: "student" | "faculty" | "admin") => {
    await ps7UpdateUserRole(userId, role);
    load();
  };

  if (error) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900">
        {error}
      </div>
    );
  }
  if (!data) return <div className="text-sm text-slate-500 p-4">Loading admin console...</div>;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
            <Users className="h-4 w-4 text-indigo-600" /> Registered Users
          </div>
          <div className="text-2xl font-extrabold text-scholar-900 mt-1">{data.analytics.total_users}</div>
          <div className="text-[11px] text-slate-500 mt-1">
            {Object.entries(data.analytics.users_by_role).map(([r, c]) => `${r}: ${c}`).join(" · ")}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
            <Database className="h-4 w-4 text-teal-600" /> PS7 Hybrid RAG Index
          </div>
          <div className="text-2xl font-extrabold text-scholar-900 mt-1">{data.ps7_index.faiss_chunks_indexed} chunks</div>
          <div className="text-[11px] text-slate-500 mt-1">FAISS + BM25 · LLM: {data.ps7_index.llm_backend}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
            <ShieldCheck className="h-4 w-4 text-emerald-600" /> PS2 Verifier Link
          </div>
          <div className="text-2xl font-extrabold text-emerald-700 capitalize mt-1">{data.ps2_health.status}</div>
          <div className="text-[11px] text-slate-500 mt-1">
            Models Ready: {String(data.ps2_health.models_available)}
          </div>
        </div>
      </div>

      {/* User Management */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h3 className="text-sm font-bold text-scholar-900">User Management &amp; RBAC</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="p-2 text-left">Name</th>
                <th className="p-2 text-left">Email</th>
                <th className="p-2 text-left">Department</th>
                <th className="p-2 text-left">Role</th>
              </tr>
            </thead>
            <tbody>
              {data.users.map((u) => (
                <tr key={u.user_id} className="border-b border-slate-100">
                  <td className="p-2 font-medium text-slate-800">{u.name}</td>
                  <td className="p-2 text-slate-600">{u.email}</td>
                  <td className="p-2 text-slate-500">{u.department}</td>
                  <td className="p-2">
                    <select
                      value={u.role}
                      onChange={(e) => handleRoleChange(u.user_id, e.target.value as "student" | "faculty" | "admin")}
                      className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                    >
                      <option value="student">student</option>
                      <option value="faculty">faculty</option>
                      <option value="admin">admin</option>
                    </select>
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
