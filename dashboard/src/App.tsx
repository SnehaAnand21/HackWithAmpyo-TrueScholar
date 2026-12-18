import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  LogOut,
  MessageSquare,
  Shield,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { fetchHealth } from "./api";
import { AdminView } from "./components/AdminView";
import { AuthPanel } from "./components/AuthPanel";
import { BenchmarkView } from "./components/BenchmarkView";
import { FacultyView } from "./components/FacultyView";
import { KnowledgeBaseView } from "./components/KnowledgeBaseView";
import { StudentChatView } from "./components/StudentChatView";
import { SystemHealthView } from "./components/SystemHealthView";
import { VerifyLab } from "./components/VerifyLab";
import { getStoredToken, ps7Health, ps7Me, setStoredToken, type PS7User } from "./ps7Api";
import type { HealthResponse } from "./types";

type Tab = "chat" | "verify" | "faculty" | "admin" | "benchmark" | "knowledge" | "system";

export default function App() {
  const [tab, setTab] = useState<Tab>("chat");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [ps7Ok, setPs7Ok] = useState(false);
  const [user, setUser] = useState<PS7User | null>(null);

  useEffect(() => {
    const poll = () => {
      fetchHealth().then(setHealth).catch(() => setHealth(null));
      ps7Health()
        .then((h) => setPs7Ok(h.status === "healthy"))
        .catch(() => setPs7Ok(false));
    };
    poll();
    const id = setInterval(poll, 15000);

    if (getStoredToken()) {
      ps7Me()
        .then((r) => setUser(r.user))
        .catch(() => {
          setStoredToken(null);
          setUser(null);
        });
    }
    return () => clearInterval(id);
  }, []);

  const handleSignOut = () => {
    setStoredToken(null);
    setUser(null);
  };

  const navItems: Array<{ id: Tab; label: string; icon: React.ReactNode }> = [
    { id: "chat", label: "Student AI Chat (PS7+PS2)", icon: <MessageSquare className="h-4 w-4" /> },
    { id: "verify", label: "PS2 Verify Lab", icon: <ShieldCheck className="h-4 w-4" /> },
    { id: "faculty", label: "Faculty Audit", icon: <UserCheck className="h-4 w-4" /> },
    { id: "admin", label: "Admin Console", icon: <Shield className="h-4 w-4" /> },
    { id: "benchmark", label: "Evaluation Metrics", icon: <BarChart3 className="h-4 w-4" /> },
    { id: "knowledge", label: "Sources & Audit Log", icon: <BookOpen className="h-4 w-4" /> },
    { id: "system", label: "Models & Health", icon: <Activity className="h-4 w-4" /> },
  ];

  const renderMain = () => {
    if (tab === "chat") {
      return user ? (
        <StudentChatView user={user} />
      ) : (
        <AuthPanel onAuthenticated={setUser} title="Student AI Assistant — Sign In" />
      );
    }
    if (tab === "faculty") {
      if (!user || !["faculty", "admin"].includes(user.role)) {
        return (
          <AuthPanel
            onAuthenticated={setUser}
            title="Faculty Dashboard — Sign In as Faculty or Admin"
          />
        );
      }
      return <FacultyView />;
    }
    if (tab === "admin") {
      if (!user || user.role !== "admin") {
        return (
          <AuthPanel
            onAuthenticated={setUser}
            title="Admin Console — Sign In as Admin"
          />
        );
      }
      return <AdminView />;
    }
    if (tab === "verify") return <VerifyLab />;
    if (tab === "benchmark") return <BenchmarkView />;
    if (tab === "knowledge") return <KnowledgeBaseView />;
    return <SystemHealthView health={health} />;
  };

  return (
    <div className="min-h-screen bg-scholar-50 flex flex-col">
      {/* Header */}
      <header className="bg-scholar-900 text-white border-b border-white/10 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-scholar-500/20 border border-scholar-500/50 flex items-center justify-center">
              <ShieldCheck className="h-6 w-6 text-scholar-500" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight font-serif">TrueScholar</h1>
                <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-scholar-500/20 text-teal-200 border border-scholar-500/30">
                  Unified PS2 + PS7
                </span>
              </div>
              <p className="text-xs text-teal-200/80">
                Ask. Verify. Trust. · Team Pacers (Harshini Kishore &amp; Sneha A) · Easwari Engineering College
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded-full border ${
                ps7Ok
                  ? "bg-cyan-500/15 text-cyan-200 border-cyan-400/30"
                  : "bg-slate-700 text-slate-300 border-slate-600"
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${ps7Ok ? "bg-cyan-400" : "bg-slate-400"}`} />
              PS7 RAG {ps7Ok ? "Online" : "Offline"}
            </span>
            <span
              className={`inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded-full border ${
                health?.models_available
                  ? "bg-emerald-500/15 text-emerald-200 border-emerald-400/30"
                  : "bg-amber-500/15 text-amber-200 border-amber-400/30"
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${health?.models_available ? "bg-emerald-400" : "bg-amber-400"}`} />
              PS2 NLI {health?.models_available ? "Ready" : "Loading"}
            </span>
            {user && (
              <button
                type="button"
                onClick={handleSignOut}
                className="inline-flex items-center gap-1.5 text-[11px] bg-white/10 hover:bg-white/20 rounded-full px-3 py-1 transition-colors"
                title="Sign out"
              >
                <span className="capitalize font-semibold">{user.role}</span>
                <LogOut className="h-3 w-3" />
              </button>
            )}
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex gap-0.5 overflow-x-auto">
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2.5 text-xs font-semibold border-b-2 transition-colors whitespace-nowrap ${
                tab === item.id
                  ? "border-scholar-500 text-white bg-white/5"
                  : "border-transparent text-teal-200/75 hover:text-white hover:bg-white/5"
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {renderMain()}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-3 text-center text-[11px] text-slate-500">
        HackWithAMYPO 2026 Grand Finale · Unified TrueScholar (PS7 Local FAISS+BM25 RAG + PS2 DeBERTa-v3 NLI Verification) · Zero Paid APIs
      </footer>
    </div>
  );
}
