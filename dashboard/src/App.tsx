import { useEffect, useState } from "react";
import { Activity, BarChart3, BookOpen, ShieldCheck } from "lucide-react";
import { fetchHealth } from "./api";
import { BenchmarkView } from "./components/BenchmarkView";
import { KnowledgeBaseView } from "./components/KnowledgeBaseView";
import { SystemHealthView } from "./components/SystemHealthView";
import { VerifyLab } from "./components/VerifyLab";
import type { HealthResponse } from "./types";

type Tab = "verify" | "benchmark" | "knowledge" | "system";

export default function App() {
  const [tab, setTab] = useState<Tab>("verify");
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    fetchHealth().then(setHealth).catch(() => setHealth(null));
    const id = setInterval(() => {
      fetchHealth().then(setHealth).catch(() => setHealth(null));
    }, 15000);
    return () => clearInterval(id);
  }, []);

  const navItems: Array<{ id: Tab; label: string; icon: React.ReactNode }> = [
    { id: "verify", label: "Live Verify Lab", icon: <ShieldCheck className="h-4 w-4" /> },
    { id: "benchmark", label: "Evaluation Metrics", icon: <BarChart3 className="h-4 w-4" /> },
    { id: "knowledge", label: "Sources & Audit Log", icon: <BookOpen className="h-4 w-4" /> },
    { id: "system", label: "Models & Health", icon: <Activity className="h-4 w-4" /> },
  ];

  return (
    <div className="min-h-screen bg-scholar-50 flex flex-col">
      {/* Header */}
      <header className="bg-scholar-900 text-white border-b border-white/10 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-scholar-500/20 border border-scholar-500/50 flex items-center justify-center">
              <ShieldCheck className="h-6 w-6 text-scholar-500" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-bold tracking-tight font-serif">TrueScholar</h1>
                <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-scholar-500/20 text-teal-200 border border-scholar-500/30">
                  PS2 Trust Engine
                </span>
              </div>
              <p className="text-xs text-teal-200/80">
                Ask. Verify. Trust. · Team Pacers (Easwari Engineering College) · Developer 2: Sneha A
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span
              className={`inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1 rounded-full border ${
                health?.models_available
                  ? "bg-emerald-500/15 text-emerald-200 border-emerald-400/30"
                  : "bg-amber-500/15 text-amber-200 border-amber-400/30"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  health?.models_available ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              {health?.models_available ? "Local NLI & MiniLM Ready" : "Models Initializing..."}
            </span>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex gap-1 overflow-x-auto">
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 text-xs font-semibold border-b-2 transition-colors whitespace-nowrap ${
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
        {tab === "verify" && <VerifyLab />}
        {tab === "benchmark" && <BenchmarkView />}
        {tab === "knowledge" && <KnowledgeBaseView />}
        {tab === "system" && <SystemHealthView health={health} />}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-3 text-center text-[11px] text-slate-500">
        HackWithAMYPO 2026 Grand Finale · Zero Paid APIs · 100% Local Open-Weight Models (all-MiniLM-L6-v2 + nli-deberta-v3-small)
      </footer>
    </div>
  );
}
