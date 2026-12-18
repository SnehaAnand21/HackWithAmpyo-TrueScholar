import type { SharedClaimItem } from "../types";
import { CLAIM_VERDICT_META } from "./TrustBadge";

interface Props {
  originalAnswer: string;
  claims: SharedClaimItem[];
  selectedClaimId: string | null;
  onSelectClaim: (claimId: string) => void;
}

export function HighlightedAnswer({
  originalAnswer,
  claims,
  selectedClaimId,
  onSelectClaim,
}: Props) {
  if (!originalAnswer) {
    return <p className="text-sm italic text-slate-400">Empty response.</p>;
  }

  const sorted = [...claims]
    .filter((c) => c.start_offset >= 0 && c.end_offset <= originalAnswer.length && c.end_offset > c.start_offset)
    .sort((a, b) => a.start_offset - b.start_offset);

  const nodes: React.ReactNode[] = [];
  let cursor = 0;

  sorted.forEach((claim) => {
    if (claim.start_offset < cursor) return;
    if (claim.start_offset > cursor) {
      nodes.push(
        <span key={`gap-${cursor}`}>{originalAnswer.slice(cursor, claim.start_offset)}</span>
      );
    }
    const meta = CLAIM_VERDICT_META[claim.verdict] || CLAIM_VERDICT_META.not_applicable;
    const isSelected = claim.claim_id === selectedClaimId;
    nodes.push(
      <button
        key={claim.claim_id}
        type="button"
        onClick={() => onSelectClaim(claim.claim_id)}
        title={`${claim.claim_id}: ${meta.label} — click to inspect evidence`}
        className={`inline text-left rounded px-1 py-0.5 transition-all cursor-pointer ${meta.highlight} ${
          isSelected ? meta.active : ""
        }`}
      >
        {originalAnswer.slice(claim.start_offset, claim.end_offset)}
        <sup className="ml-1 text-[10px] font-bold opacity-70">{claim.claim_id.replace("CLM-", "C")}</sup>
      </button>
    );
    cursor = claim.end_offset;
  });

  if (cursor < originalAnswer.length) {
    nodes.push(<span key={`tail-${cursor}`}>{originalAnswer.slice(cursor)}</span>);
  }

  return (
    <div>
      <div className="rounded-xl border border-slate-200 bg-white p-4 leading-relaxed text-[15px] text-slate-800 shadow-sm">
        {nodes}
      </div>
      <div className="mt-3 flex flex-wrap gap-2 text-xs">
        {Object.entries(CLAIM_VERDICT_META).map(([key, meta]) => (
          <span
            key={key}
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 ${meta.badge}`}
          >
            {meta.label}
          </span>
        ))}
      </div>
    </div>
  );
}
