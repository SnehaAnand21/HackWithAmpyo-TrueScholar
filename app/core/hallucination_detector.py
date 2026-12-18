"""Module 5: Evidence-Grounded Hallucination Detection & Citation Audit.

Classifies every extracted claim into:
- supported: logically entailed by retrieved academic evidence
- contradicted: directly conflicts with retrieved evidence
- insufficient_evidence: neutral / no relevant passage (NOT automatically called fabricated)
- misleading: partial/distorted truth, overgeneralization, or conflicting citation/evidence
- fabricated: satisfies a strict, defensible rule (invalid citation on ungrounded/refuted
  factual claim OR extreme high-confidence contradiction with fabricated facts/numbers)
- not_applicable: non-factual conversational, opinion, or assumption statement

Also audits inline citation markers against supplied evidence passages.
"""

import re
from typing import Dict, List, Optional, Tuple

from app.config import Settings
from app.core.nli_engine import NLIEngine
from app.schemas.common import (
    CitationCheck,
    ClaimVerdict,
    ContradictionRecord,
    EvidencePassageInput,
    ExtractedClaim,
    MatchedEvidence,
    NLIProbabilities,
)

_ABSOLUTE_QUANTIFIERS = re.compile(
    r"\b(?:always|never|100%|guaranteed|in every case|without exception|all .* are|no .* ever|impossible|proves conclusively)\b",
    re.IGNORECASE,
)


def audit_citations(
    claims: List[ExtractedClaim],
    passages: List[EvidencePassageInput],
) -> Tuple[List[CitationCheck], set[str]]:
    """Verify inline citation markers (e.g., [DOC-1], [1], (Smith, 2020)) against supplied passages.

    Returns:
        (list of CitationCheck objects, set of claim_ids that contain invalid/fabricated citations)
    """
    checks: List[CitationCheck] = []
    invalid_claim_ids: set[str] = set()
    if not claims:
        return checks, invalid_claim_ids

    passage_ids = {p.passage_id.lower(): p for p in passages}
    doc_ids = {p.document_id.lower(): p for p in passages}
    doc_titles = [(p.document_title.lower(), p) for p in passages]

    for claim in claims:
        for marker in claim.cited_markers:
            inner = marker.strip("[]() ").lower()
            if not inner:
                continue

            # Ignore pure formatting brackets like [note] unless numeric or doc-like
            if inner in {"note", "example", "todo"}:
                continue

            # Numeric citation [1], [2], ...
            if inner.isdigit():
                idx = int(inner)
                if 1 <= idx <= len(passages):
                    matched_p = passages[idx - 1]
                    checks.append(
                        CitationCheck(
                            marker=marker,
                            matched_document_id=matched_p.document_id,
                            matched_passage_id=matched_p.passage_id,
                            is_valid=True,
                            reason=f"Citation {marker} maps to retrieved passage '{matched_p.document_title}'.",
                        )
                    )
                else:
                    invalid_claim_ids.add(claim.claim_id)
                    checks.append(
                        CitationCheck(
                            marker=marker,
                            is_valid=False,
                            reason=(
                                f"Citation {marker} references source index {idx}, "
                                f"but only {len(passages)} source passage(s) were retrieved."
                            ),
                        )
                    )
                continue

            # Passage ID or Document ID match
            matched_p: Optional[EvidencePassageInput] = (
                passage_ids.get(inner) or doc_ids.get(inner)
            )
            if not matched_p:
                # Try matching author/year or title tokens
                tokens = [t for t in re.findall(r"[a-z0-9]{3,}", inner) if t not in {"et", "al"}]
                for title_low, p in doc_titles:
                    haystack = f"{title_low} {p.text.lower()} {p.document_id.lower()}"
                    if tokens and all(t in haystack for t in tokens[:2]):
                        matched_p = p
                        break

            if matched_p:
                checks.append(
                    CitationCheck(
                        marker=marker,
                        matched_document_id=matched_p.document_id,
                        matched_passage_id=matched_p.passage_id,
                        is_valid=True,
                        reason=f"Citation {marker} matched retrieved source '{matched_p.document_title}'.",
                    )
                )
            else:
                invalid_claim_ids.add(claim.claim_id)
                checks.append(
                    CitationCheck(
                        marker=marker,
                        is_valid=False,
                        reason=(
                            f"Citation {marker} could not be found among the {len(passages)} "
                            "retrieved academic source passage(s) — possible fabricated citation."
                        ),
                    )
                )

    return checks, invalid_claim_ids


class HallucinationDetector:
    """Determines evidence-grounded per-claim verdicts from NLI, similarity, and conflicts."""

    def __init__(self, nli_engine: NLIEngine, settings: Settings) -> None:
        self.nli_engine = nli_engine
        self.settings = settings

    def classify_claim(
        self,
        claim: ExtractedClaim,
        ev_list: List[MatchedEvidence],
        claim_contradictions: List[ContradictionRecord],
        has_invalid_citation: bool,
    ) -> Tuple[ClaimVerdict, float, str, Optional[MatchedEvidence], Optional[NLIProbabilities]]:
        """Classify a single claim and compute its claim-level support score (0..100).

        Returns:
            (verdict, support_score, detection_basis, primary_evidence, aggregated_nli)
        """
        if not claim.is_verifiable:
            return ClaimVerdict.NOT_APPLICABLE, 0.0, "non_factual_statement", None, None

        relevant = [e for e in ev_list if e.is_relevant]
        if not relevant:
            if has_invalid_citation:
                return (
                    ClaimVerdict.FABRICATED,
                    5.0,
                    "invalid_citation_and_no_evidence",
                    None,
                    None,
                )
            return ClaimVerdict.INSUFFICIENT_EVIDENCE, 0.0, "no_relevant_evidence", None, None

        best_sup, strongest_con, agg_nli = self.nli_engine.aggregate_evidence_nli(ev_list)
        if agg_nli is None or best_sup is None:
            return ClaimVerdict.INSUFFICIENT_EVIDENCE, 0.0, "no_nli_evaluation", relevant[0], None

        has_contradiction = len(claim_contradictions) > 0
        has_numeric_conflict = any(bool(e.numeric_conflicts) for e in relevant)
        max_ent = best_sup.nli.entailment if best_sup.nli else 0.0
        max_con = strongest_con.nli.contradiction if (strongest_con and strongest_con.nli) else 0.0
        top_sim = max(e.semantic_similarity for e in relevant)
        has_overgeneralization = bool(_ABSOLUTE_QUANTIFIERS.search(claim.text))

        # 1. Strict FABRICATED rule (defensible, evaluated — never triggered by neutral alone)
        if has_invalid_citation and (has_contradiction or max_ent < 0.35):
            primary = strongest_con if has_contradiction and strongest_con else best_sup
            score = round(max(0.0, (1.0 - max_con) * 15.0), 1)
            return ClaimVerdict.FABRICATED, score, "fabricated_citation_ungrounded", primary, agg_nli

        if (
            has_contradiction
            and has_numeric_conflict
            and max_con >= 0.85
            and max_ent < 0.20
            and top_sim >= 0.45
        ):
            score = round(max(0.0, (1.0 - max_con) * 15.0), 1)
            return ClaimVerdict.FABRICATED, score, "severe_numeric_fabrication", strongest_con, agg_nli

        # 2. Mixed support + contradiction OR absolute overgeneralization on neutral/partial evidence -> MISLEADING
        if has_contradiction and max_ent >= 0.50:
            score = round(min(55.0, max(20.0, 50.0 * max_ent - 30.0 * max_con + 25.0)), 1)
            return ClaimVerdict.MISLEADING, score, "conflicting_mixed_evidence", strongest_con, agg_nli

        if has_invalid_citation and max_ent >= 0.35:
            score = round(min(60.0, max(25.0, max_ent * 60.0)), 1)
            return ClaimVerdict.MISLEADING, score, "misattributed_citation", best_sup, agg_nli

        if has_overgeneralization and max_con >= 0.35 and max_ent < 0.65:
            score = round(min(50.0, max(15.0, max_ent * 50.0)), 1)
            return ClaimVerdict.MISLEADING, score, "overgeneralized_assertion", strongest_con or best_sup, agg_nli

        # 3. Direct CONTRADICTION (NLI contradiction or deterministic numeric/negation conflict)
        if has_contradiction:
            # Score drops sharply with contradiction probability
            score = round(max(0.0, (1.0 - max(max_con, 0.70)) * 40.0), 1)
            return ClaimVerdict.CONTRADICTED, score, "nli_or_factual_contradiction", strongest_con or best_sup, agg_nli

        # 4. SUPPORTED (entailment >= threshold, with no contradiction)
        ent_threshold = self.settings.nli_entailment_threshold
        if (
            (max_ent >= ent_threshold and max_ent > max_con)
            or (
                max_ent >= 0.42
                and top_sim >= self.settings.high_similarity_threshold
                and best_sup.lexical_overlap >= 0.65
                and max_con < 0.25
            )
            or (
                # Near-verbatim grounding guard: handles small-model MNLI neutral quirk
                # on exact/context-prefixed statements ONLY when zero conflict exists
                (
                    (top_sim >= 0.82 and best_sup.lexical_overlap >= 0.78)
                    or (top_sim >= 0.76 and best_sup.lexical_overlap >= 0.95)
                )
                and max_con < 0.05
                and not best_sup.negation_conflict
                and not has_numeric_conflict
                and not has_overgeneralization
            )
        ):
            if max_ent >= ent_threshold:
                basis = "nli_entailed"
                raw_support = 100.0 * (0.72 * max_ent + 0.28 * min(1.0, top_sim))
            else:
                basis = "high_overlap_verified_no_conflict"
                raw_support = 100.0 * (0.65 * top_sim + 0.35 * best_sup.lexical_overlap)
            score = round(min(100.0, max(55.0, raw_support)), 1)
            return ClaimVerdict.SUPPORTED, score, basis, best_sup, agg_nli

        # 5. Moderate contradiction below strict threshold with high topical overlap -> MISLEADING
        if max_con >= 0.42 and max_con > max_ent and top_sim >= 0.45:
            score = round(max(15.0, (1.0 - max_con) * 55.0), 1)
            return ClaimVerdict.MISLEADING, score, "moderate_semantic_conflict", strongest_con or best_sup, agg_nli

        # 6. Otherwise NEUTRAL -> INSUFFICIENT EVIDENCE (never falsely called fabricated!)
        score = round(min(50.0, max(10.0, (0.5 * max_ent + 0.5 * agg_nli.neutral * 0.4) * 100.0)), 1)
        return ClaimVerdict.INSUFFICIENT_EVIDENCE, score, "neutral_insufficient_evidence", best_sup, agg_nli
