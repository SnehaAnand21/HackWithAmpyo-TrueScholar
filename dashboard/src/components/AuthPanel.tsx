import { useState } from "react";
import { GraduationCap, KeyRound, Loader2, Shield, UserCheck } from "lucide-react";
import { ps7Login, ps7Register, setStoredToken, type PS7User } from "../ps7Api";

interface Props {
  onAuthenticated: (user: PS7User) => void;
  title?: string;
}

export function AuthPanel({ onAuthenticated, title = "Sign in to TrueScholar Portal" }: Props) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"student" | "faculty" | "admin">("student");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDemoLogin = async (demoEmail: string, demoPw: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await ps7Login(demoEmail, demoPw);
      setStoredToken(res.access_token);
      onAuthenticated(res.user);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not connect to PS7 backend (port 8000).");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res =
        mode === "login"
          ? await ps7Login(email, password)
          : await ps7Register({
              name,
              email,
              password,
              role,
              department: "Information Technology",
            });
      setStoredToken(res.access_token);
      onAuthenticated(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
      <div className="text-center space-y-1">
        <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-scholar-900 text-scholar-500">
          <KeyRound className="h-5 w-5" />
        </div>
        <h2 className="text-lg font-bold text-scholar-900">{title}</h2>
        <p className="text-xs text-slate-500">
          Role-based JWT authentication for Student, Faculty &amp; Admin portals (PS7 Backend)
        </p>
      </div>

      {/* One-Click Demo Accounts for Judges */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        <button
          type="button"
          disabled={loading}
          onClick={() => handleDemoLogin("student@truescholar.edu", "student123")}
          className="rounded-xl border border-emerald-200 bg-emerald-50 hover:bg-emerald-100 p-3 text-left transition-colors"
        >
          <GraduationCap className="h-4 w-4 text-emerald-700 mb-1" />
          <div className="text-xs font-bold text-emerald-900">Student Demo</div>
          <div className="text-[10px] text-emerald-700">AI Chat + Trust</div>
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => handleDemoLogin("faculty@truescholar.edu", "faculty123")}
          className="rounded-xl border border-teal-200 bg-teal-50 hover:bg-teal-100 p-3 text-left transition-colors"
        >
          <UserCheck className="h-4 w-4 text-teal-700 mb-1" />
          <div className="text-xs font-bold text-teal-900">Faculty Demo</div>
          <div className="text-[10px] text-teal-700">Docs + Citation Audit</div>
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={() => handleDemoLogin("admin@truescholar.edu", "admin123")}
          className="rounded-xl border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 p-3 text-left transition-colors"
        >
          <Shield className="h-4 w-4 text-indigo-700 mb-1" />
          <div className="text-xs font-bold text-indigo-900">Admin Demo</div>
          <div className="text-[10px] text-indigo-700">Users + Monitoring</div>
        </button>
      </div>

      <div className="relative text-center text-[11px] text-slate-400">
        <span className="bg-white px-2 relative z-10">or {mode === "login" ? "sign in with email" : "create account"}</span>
        <div className="absolute inset-x-0 top-1/2 h-px bg-slate-200" />
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        {mode === "register" && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Full Name"
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as "student" | "faculty" | "admin")}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="student">Student</option>
              <option value="faculty">Faculty</option>
              <option value="admin">Admin</option>
            </select>
          </div>
        )}
        <input
          required
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email address"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          required
          type="password"
          minLength={6}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Password"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </div>
        )}
        <button
          type="submit"
          disabled={loading}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-scholar-900 hover:bg-scholar-800 text-white text-sm font-semibold py-2.5"
        >
          {loading && <Loader2 className="h-4 w-4 animate-spin" />}
          {mode === "login" ? "Sign In" : "Register Account"}
        </button>
      </form>

      <div className="text-center text-xs text-slate-500">
        {mode === "login" ? "Need an account?" : "Already have an account?"}{" "}
        <button
          type="button"
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError(null);
          }}
          className="text-scholar-700 font-semibold hover:underline"
        >
          {mode === "login" ? "Register" : "Sign In"}
        </button>
      </div>
    </div>
  );
}
