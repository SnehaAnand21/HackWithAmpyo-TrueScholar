import { Cpu, HardDrive, ShieldCheck, WifiOff } from "lucide-react";
import type { HealthResponse } from "../types";

export function SystemHealthView({ health }: { health: HealthResponse | null }) {
  if (!health) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
        Connecting to verification service at <code>http://127.0.0.1:8001/health</code>...
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-500"><ShieldCheck className="h-4 w-4 text-emerald-600" /> Service Status</div>
          <div className="text-xl font-bold capitalize mt-1 text-scholar-900">{health.status}</div>
          <div className="text-[11px] text-slate-500 mt-1">v{health.version} · {health.trusted_reference_count} refs</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-500"><Cpu className="h-4 w-4 text-teal-600" /> Inference Device</div>
          <div className="text-xl font-bold uppercase mt-1 text-scholar-900">{health.device}</div>
          <div className="text-[11px] text-slate-500 mt-1">No GPU required · SLA &lt;10s</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-500"><HardDrive className="h-4 w-4 text-indigo-600" /> RAM Footprint</div>
          <div className="text-xl font-bold mt-1 text-scholar-900">{health.memory_usage_mb.toFixed(0)} MB</div>
          <div className="text-[11px] text-slate-500 mt-1">
            {health.system_memory_available_gb.toFixed(1)} GB free / {health.system_memory_total_gb.toFixed(1)} GB
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-500"><WifiOff className="h-4 w-4 text-amber-600" /> API Sovereignty</div>
          <div className="text-xl font-bold mt-1 text-scholar-900">100% Local</div>
          <div className="text-[11px] text-slate-500 mt-1">Zero paid APIs · offline_mode={String(health.offline_mode)}</div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <h3 className="text-sm font-bold text-scholar-900">Loaded Open-Weight Models</h3>
        {health.models.map((m) => (
          <div key={m.name} className="rounded-lg border border-slate-200 bg-slate-50 p-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-sm font-mono font-semibold text-scholar-900">{m.name}</div>
              <div className="text-xs text-slate-500">{m.role}</div>
              {m.error && <div className="text-xs text-red-700 mt-1">{m.error}</div>}
            </div>
            <div className="flex items-center gap-2">
              {m.load_time_ms != null && (
                <span className="text-xs text-slate-500">{m.load_time_ms.toFixed(0)} ms load</span>
              )}
              <span
                className={`px-3 py-1 rounded-full text-xs font-semibold ${
                  m.loaded ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
                }`}
              >
                {m.loaded ? "Loaded & Ready" : "Unavailable"}
              </span>
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm text-xs text-slate-700 space-y-2">
        <h3 className="text-sm font-bold text-scholar-900">Dual API Contract Endpoints</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <div className="font-semibold text-scholar-800 mb-1">Shared Integration Contract (Harshini ↔ Sneha)</div>
            <code className="block">POST /verify</code>
            <code className="block">GET  /health</code>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <div className="font-semibold text-scholar-800 mb-1">Official HackWithAMYPO PS2 Contract</div>
            <code className="block">POST /api/v1/verify</code>
            <code className="block">GET  /api/v1/health</code>
          </div>
        </div>
      </div>
    </div>
  );
}
