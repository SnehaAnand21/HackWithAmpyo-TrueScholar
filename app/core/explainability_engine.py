"""Module 9: Explainable AI (XAI) Engine.

Generates human-readable, evidence-grounded explanations for every extracted claim
and the overall answer verdict. NEVER invents citations or fabricates evidence.
"""

from typing import List, Optional

from app.schemas.common import (
    CitationCheck,
    ClaimEvaluation,
    ClaimVerdict,
    ContradictionRecord,
    ExtractedClaim,
    MatchedEvidence,
    NLIProbabilities,
    ScoreBreakdown,
    TrustVerdict,
)


def _format_source_ref(ev: MatchedEvidence) -> str:
    page = f" (p. {ev.page_number})" if ev.page_number is not None else ""
    return f"'{ev.document_title}'{page} [{ev.passage_id}]"


class ExplainabilityEngine:
    """Produces grounded explanations and corrective recommendations."""

    def explain_claim(
        self,
        claim: ExtractedClaim,
        verdict: ClaimVerdict,
        detection_basis: str,
        primary_ev: Optional[MatchedEvidence],
        nli_result: Optional[NLIProbabilities],
        claim_contradictions: List[ContradictionRecord],
        citation_checks: List[CitationCheck],
    ) -> tuple[str, Optional[str]]:
        """Return (explanation, recommendation) grounded strictly in supplied evidence."""
        if verdict == ClaimVerdict.NOT_APPLICABLE:
            return (
                f"Classified as '{claim.statement_type.value}' rather than a verifiable factual "
                "assertion; excluded from factual verification scoring.",
                None,
            )

        if verdict == ClaimVerdict.FABRICATED:
            if detection_basis == "invalid_citation_and_no_evidence":
                bad = [c.marker for c in citation_checks if not c.is_valid]
                return (
                    f"This factual claim cites non-existent source(s) ({', '.join(bad)}) and has no "
                    "matching retrieved evidence in the provided academic knowledge base.",
                    "Remove the fabricated citation and verify this statement against an authentic institutional source.",
                )
            if detection_basis == "fabricated_citation_ungrounded" and primary_ev:
                return (
                    f"Flagged as likely fabricated: the cited reference could not be verified among "
                    f"retrieved documents, and available passage {_format_source_ref(primary_ev)} "
                    f"does not support the claim (NLI entailment={nli_result.entailment:.0%}, "
                    f"contradiction={nli_result.contradiction:.0%})."
                    if nli_result
                    else f"Flagged as likely fabricated: invalid citation and ungrounded against {_format_source_ref(primary_ev)}.",
                    "Reject or replace this claim with a verified excerpt and accurate citation.",
                )
            if claim_contradictions:
                ctr = claim_contradictions[0]
                return (
                    f"Flagged as fabricated due to a high-confidence direct conflict with "
                    f"{_format_source_ref(primary_ev) if primary_ev else ctr.evidence_id}: "
                    f"{ctr.explanation}",
                    "Do not present this statement to learners; consult the conflicting academic source directly.",
                )

        if verdict == ClaimVerdict.CONTRADICTED:
            if claim_contradictions:
                ctr = claim_contradictions[0]
                return (
                    f"This claim is contradicted by the retrieved source. {ctr.explanation}",
                    "Correct this statement to align with the cited academic source or escalate for faculty review.",
                )
            if primary_ev and nli_result:
                return (
                    f"Contradicted by {_format_source_ref(primary_ev)} "
                    f"(DeBERTa NLI contradiction={nli_result.contradiction:.0%}, "
                    f"semantic similarity={primary_ev.semantic_similarity:.2f}).",
                    "Review the conflicting excerpt before accepting this claim.",
                )

        if verdict == ClaimVerdict.MISLEADING:
            if detection_basis == "conflicting_mixed_evidence" and primary_ev:
                return (
                    f"Potentially misleading: retrieved sources show mixed signals — some evidence "
                    f"partially overlaps while {_format_source_ref(primary_ev)} raises a contradiction "
                    f"(NLI entailment={nli_result.entailment:.0%}, contradiction={nli_result.contradiction:.0%})."
                    if nli_result
                    else f"Potentially misleading due to conflicting evidence in {_format_source_ref(primary_ev)}.",
                    "Qualify this statement carefully and resolve conflicting evidence before sharing.",
                )
            if detection_basis == "misattributed_citation":
                return (
                    "Potentially misleading: the statement aligns with retrieved content, "
                    "but an attached citation marker does not match any retrieved source passage.",
                    "Replace the invalid citation marker with the actual supporting source ID.",
                )
            if detection_basis == "overgeneralized_assertion":
                return (
                    f"Potentially misleading: the claim uses absolute wording (e.g., 'always'/'never'/'100%') "
                    f"that is not fully entailed by {_format_source_ref(primary_ev) if primary_ev else 'the retrieved evidence'}.",
                    "Soften absolute phrasing to accurately reflect the scope of the source document.",
                )
            return (
                f"Potentially misleading: high topical similarity with {_format_source_ref(primary_ev) if primary_ev else 'source'}, "
                f"but NLI detects partial semantic conflict"
                f"{f' (contradiction={nli_result.contradiction:.0%} vs entailment={nli_result.entailment:.0%})' if nli_result else ''}.",
                "Human review recommended to verify exact wording against the source.",
            )

        if verdict == ClaimVerdict.SUPPORTED:
            if detection_basis == "high_overlap_verified_no_conflict" and primary_ev:
                return (
                    f"Supported by {_format_source_ref(primary_ev)}: near-verbatim lexical and "
                    f"semantic match (similarity={primary_ev.semantic_similarity:.2f}, "
                    f"lexical overlap={primary_ev.lexical_overlap:.0%}) with zero contradiction signals "
                    f"(raw NLI neutral={nli_result.neutral:.0%}, contradiction={nli_result.contradiction:.0%}).",
                    None,
                )
            if primary_ev and nli_result:
                return (
                    f"Supported by {_format_source_ref(primary_ev)}: DeBERTa NLI confirms logical "
                    f"entailment ({nli_result.entailment:.0%}) with semantic similarity "
                    f"{primary_ev.semantic_similarity:.2f} (note: similarity indicates relevance, "
                    f"while entailment confirms logical support).",
                    None,
                )

        # INSUFFICIENT_EVIDENCE (explicitly distinguish from fabrication!)
        if primary_ev is None:
            return (
                "Insufficient evidence: no retrieved academic passage met the relevance threshold "
                "for this claim. Lack of evidence does NOT prove the claim is fabricated.",
                "Retrieve additional institutional documents or mark this claim as unverified.",
            )
        if nli_result:
            return (
                f"Insufficient evidence: the closest retrieved passage {_format_source_ref(primary_ev)} "
                f"has semantic similarity {primary_ev.semantic_similarity:.2f}, but NLI classifies "
                f"the relationship as '{nli_result.predicted_label}' (entailment={nli_result.entailment:.0%}, "
                f"neutral={nli_result.neutral:.0%}, contradiction={nli_result.contradiction:.0%}). "
                "Neutral evidence does NOT prove fabrication.",
                "Supplement retrieval with more specific source passages or require faculty review.",
            )
        return (
            "Insufficient evidence to confirm or refute this claim using the supplied sources.",
            "Provide additional reference context to verify this claim.",
        )

    def build_overall_summary(
        self,
        verdict: TrustVerdict,
        score_breakdown: ScoreBreakdown,
        reliability_score: Optional[float],
        contradictions: List[ContradictionRecord],
        cross_source: List[ContradictionRecord],
        citation_checks: List[CitationCheck],
    ) -> tuple[str, List[str]]:
        """Build overall verdict explanation and actionable LMS recommendations."""
        recs: List[str] = []
        v = score_breakdown.verifiable_claims

        if verdict == TrustVerdict.UNAVAILABLE:
            return (
                "Verification could not be completed because required local ML models "
                "(MiniLM embeddings / DeBERTa NLI) are unavailable.",
                ["Run scripts/download_models.py and check GET /health for model status."],
            )

        if v == 0:
            return (
                "The response contains no verifiable factual claims (e.g., conversational "
                "text, opinions, or empty input), so it is marked Unverifiable.",
                ["Provide a factual answer containing checkable assertions for verification."],
            )

        if verdict == TrustVerdict.TRUSTWORTHY:
            summary = (
                f"Trustworthy ({reliability_score:.1f}/100): {score_breakdown.supported_count}/{v} "
                "verifiable factual claims are logically entailed by retrieved academic sources, "
                "with zero detected contradictions or fabricated citations."
            )
            recs.append("Safe to display to learners alongside clickable source citations.")
        elif verdict == TrustVerdict.PARTIALLY_RELIABLE:
            summary = (
                f"Partially Reliable ({reliability_score:.1f}/100): {score_breakdown.supported_count}/{v} "
                f"claims are supported, while {score_breakdown.insufficient_evidence_count} lack "
                f"sufficient evidence and {score_breakdown.contradicted_count + score_breakdown.misleading_count} "
                "require attention."
            )
            recs.append("Display inline claim highlights so learners can distinguish verified facts from unsupported statements.")
            if score_breakdown.insufficient_evidence_count > 0:
                recs.append("Expand document retrieval to verify unsupported claims.")
        elif verdict == TrustVerdict.UNVERIFIABLE:
            summary = (
                f"Unverifiable: insufficient retrieved evidence to confirm or refute "
                f"the {v} extracted factual claim(s). Absence of evidence is not treated as proof of fabrication."
            )
            recs.append("Do not present as verified institutional fact until supporting passages are retrieved.")
        elif verdict == TrustVerdict.MISLEADING:
            summary = (
                f"Misleading ({reliability_score:.1f}/100): {len(contradictions)} contradiction(s) or "
                f"misleading claim(s) conflict with retrieved academic evidence across {v} factual claims."
            )
            recs.append("Hold for human/faculty review before publishing to learners.")
            recs.append("Inspect highlighted conflicting spans and source excerpts below.")
        else:  # FABRICATED
            summary = (
                f"Fabricated ({reliability_score:.1f}/100): strict fabrication criteria were triggered "
                f"({score_breakdown.fabricated_count} fabricated claim(s), {score_breakdown.contradicted_count} contradicted)."
            )
            recs.append("Block/reject this response from automated learner delivery.")
            recs.append("Require regenerated answer grounded strictly in verified institutional sources.")

        if cross_source:
            recs.append(
                f"Alert: {len(cross_source)} cross-source contradiction(s) were detected in the "
                "retrieved knowledge base — faculty should audit conflicting documents."
            )
        invalid_cits = [c for c in citation_checks if not c.is_valid]
        if invalid_cits:
            recs.append(
                f"Audit {len(invalid_cits)} invalid/unmatched citation marker(s) found in the answer."
            )

        return summary, recs
