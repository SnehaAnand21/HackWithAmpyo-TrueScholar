import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import type { TrustVerdict } from "../types";

const VERDICT_STYLES: Record<
  string,
  { bg: string; text: string; border: string; icon: React.ReactNode }
> = {
  Trustworthy: {
    bg: "bg-emerald-50",
    text: "text-emerald-800",
    border: "border-emerald-300",
    icon: <ShieldCheck className="h-4 w-4 text-emerald-600" />,
  },
  "Partially Reliable": {
    bg: "bg-teal-50",
    text: "text-teal-800",
    border: "border-teal-300",
    icon: <CheckCircle2 className="h-4 w-4 text-teal-600" />,
  },
  Unverifiable: {
    bg: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-300",
    icon: <HelpCircle className="h-4 w-4 text-amber-600" />,
  },
  Misleading: {
    bg: "bg-orange-50",
    text: "text-orange-800",
    border: "border-orange-300",
    icon: <AlertTriangle className="h-4 w-4 text-orange-600" />,
  },
  Fabricated: {
    bg: "bg-red-50",
    text: "text-red-800",
    border: "border-red-300",
    icon: <AlertOctagon className="h-4 w-4 text-red-600" />,
  },
  "Verification unavailable": {
    bg: "bg-slate-100",
    text: "text-slate-700",
    border: "border-slate-300",
    icon: <ShieldAlert className="h-4 w-4 text-slate-500" />,
  },
};

export function TrustBadge({
  verdict,
  size = "md",
}: {
  verdict: TrustVerdict | string;
  size?: "sm" | "md" | "lg";
}) {
  const style = VERDICT_STYLES[verdict] || VERDICT_STYLES["Verification unavailable"];
  const sizeCls =
    size === "lg"
      ? "px-4 py-1.5 text-sm font-semibold gap-2"
      : size === "sm"
      ? "px-2 py-0.5 text-xs font-medium gap-1"
      : "px-3 py-1 text-xs font-semibold gap-1.5";
  return (
    <span
      className={`inline-flex items-center rounded-full border ${style.bg} ${style.text} ${style.border} ${sizeCls}`}
    >
      {style.icon}
      {verdict}
    </span>
  );
}

export const CLAIM_VERDICT_META: Record<
  string,
  { label: string; highlight: string; active: string; badge: string }
> = {
  supported: {
    label: "Supported",
    highlight: "bg-emerald-100/90 text-emerald-950 border-b-2 border-emerald-500 hover:bg-emerald-200",
    active: "ring-2 ring-emerald-600 bg-emerald-200",
    badge: "bg-emerald-100 text-emerald-800 border-emerald-300",
  },
  contradicted: {
    label: "Contradicted",
    highlight: "bg-red-100/90 text-red-950 border-b-2 border-red-500 hover:bg-red-200",
    active: "ring-2 ring-red-600 bg-red-200",
    badge: "bg-red-100 text-red-800 border-red-300",
  },
  insufficient_evidence: {
    label: "Insufficient Evidence",
    highlight: "bg-amber-100/90 text-amber-950 border-b-2 border-amber-500 hover:bg-amber-200",
    active: "ring-2 ring-amber-600 bg-amber-200",
    badge: "bg-amber-100 text-amber-800 border-amber-300",
  },
  misleading: {
    label: "Misleading",
    highlight: "bg-orange-100/90 text-orange-950 border-b-2 border-orange-500 hover:bg-orange-200",
    active: "ring-2 ring-orange-600 bg-orange-200",
    badge: "bg-orange-100 text-orange-800 border-orange-300",
  },
  fabricated: {
    label: "Fabricated",
    highlight: "bg-rose-200/90 text-rose-950 border-b-2 border-rose-700 hover:bg-rose-300",
    active: "ring-2 ring-rose-700 bg-rose-300",
    badge: "bg-rose-100 text-rose-900 border-rose-400",
  },
  not_applicable: {
    label: "Non-factual",
    highlight: "bg-slate-100 text-slate-600 border-b border-dashed border-slate-400 hover:bg-slate-200",
    active: "ring-2 ring-slate-500 bg-slate-200",
    badge: "bg-slate-100 text-slate-600 border-slate-300",
  },
};
