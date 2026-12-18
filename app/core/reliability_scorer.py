"""Modules 7 & 10: Transparent Reliability Scoring Engine & Hallucination Risk Analysis.

Mathematical Reliability Formula (0-100, transparent evidence-based heuristic):
    Let V = number of verifiable factual claims (V > 0):
        R_sup  = supported_count / V
        R_con  = (contradicted_count + fabricated_count + 0.5 * misleading_count) / V
        R_uns  = insufficient_evidence_count / V
        C_cov  = (verifiable claims with >= 1 relevant passage) / V
        E_str  = mean(semantic_similarity of primary evidence for supported claims)
        U_unc  = mean(1 - model_confidence across NLI-evaluated claims)

    Base score (0..1):
        base = 0.55 * R_sup + 0.20 * C_cov + 0.15 * E_str - 0.45 * R_con - 0.10 * U_unc
    Neutral-only cap:
        If R_sup == 0 and R_con == 0 (all verifiable claims lack sufficient evidence),
        score is anchored low-neutral (~25-40) rather than penalized as contradicted or
        rewarded as trustworthy.
    Final score:
        reliability_score = round(clamp(base, 0.0, 1.0) * 100.0, 1)

Hallucination Risk Index (0.0-1.0, Module 10):
    risk = clamp(
        0.45 * ((contradicted + fabricated + 0.6 * misleading) / V)
        + 0.25 * (insufficient_evidence / V)
        + 0.15 * invalid_citation_ratio
        + 0.15 * U_unc,
        0.0, 1.0
    )

NOTE: Neither metric is advertised as a statistically calibrated probability unless
evaluated/calibrated on a target institutional corpus.
"""

from typing import Dict, List, Optional

from app.schemas.common import (
    CitationCheck,
    ClaimEvaluation,
    ClaimVerdict,
    HallucinationRiskResult,
    RiskCategory,
    ScoreBreakdown,
)


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


class ReliabilityScorer:
    """Computes interpretable evidence-based Reliability Score (0-100) and Hallucination Risk."""

    FORMULA_DESCRIPTION = (
        "score = clamp(0.60*support_ratio + 0.20*coverage + 0.20*evidence_strength "
        "- 0.50*contradiction_weight - 0.10*uncertainty, 0, 1) * 100"
    )

    def compute_score(
        self,
        claim_evals: List[ClaimEvaluation],
        source_count: int,
        cross_source_conflict_count: int = 0,
    ) -> tuple[Optional[float], ScoreBreakdown]:
        total = len(claim_evals)
        verifiable = [c for c in claim_evals if c.is_verifiable]
        v_count = len(verifiable)

        sup = sum(1 for c in verifiable if c.verdict == ClaimVerdict.SUPPORTED)
        con = sum(1 for c in verifiable if c.verdict == ClaimVerdict.CONTRADICTED)
        ins = sum(1 for c in verifiable if c.verdict == ClaimVerdict.INSUFFICIENT_EVIDENCE)
        mis = sum(1 for c in verifiable if c.verdict == ClaimVerdict.MISLEADING)
        fab = sum(1 for c in verifiable if c.verdict == ClaimVerdict.FABRICATED)
        non_fact = total - v_count

        # Handle answers containing NO verifiable factual claims separately
        if v_count == 0:
            return None, ScoreBreakdown(
                formula=self.FORMULA_DESCRIPTION,
                total_claims=total,
                verifiable_claims=0,
                supported_count=0,
                contradicted_count=0,
                insufficient_evidence_count=0,
                misleading_count=0,
                fabricated_count=0,
                non_factual_count=non_fact,
                explanation=(
                    "No verifiable factual claims were identified in this response "
                    "(e.g., conversational filler, opinion, or empty answer). "
                    "Reliability scoring is skipped rather than assigning an artificial score."
                ),
            )

        # Handle missing evidence entirely
        if source_count == 0 and fab == 0:
            return None, ScoreBreakdown(
                formula=self.FORMULA_DESCRIPTION,
                total_claims=total,
                verifiable_claims=v_count,
                supported_count=sup,
                contradicted_count=con,
                insufficient_evidence_count=ins,
                misleading_count=mis,
                fabricated_count=fab,
                non_factual_count=non_fact,
                support_ratio=0.0,
                contradiction_ratio=0.0,
                unsupported_ratio=1.0,
                evidence_coverage=0.0,
                mean_evidence_strength=0.0,
                explanation=(
                    f"{v_count} factual claim(s) were extracted, but no source evidence passages "
                    "were supplied. Without evidence, reliability cannot be scored."
                ),
            )

        r_sup = sup / v_count
        r_con_weighted = (con + fab + 0.55 * mis) / v_count
        r_con_strict = (con + fab) / v_count
        r_uns = ins / v_count

        covered = sum(1 for c in verifiable if c.evidence_ids)
        c_cov = covered / v_count

        sup_sims = [
            c.semantic_similarity
            for c in verifiable
            if c.verdict == ClaimVerdict.SUPPORTED and c.semantic_similarity is not None
        ]
        all_sims = [
            c.semantic_similarity
            for c in verifiable
            if c.semantic_similarity is not None
        ]
        if sup_sims:
            e_str = sum(sup_sims) / len(sup_sims)
        elif all_sims:
            e_str = 0.25 * (sum(all_sims) / len(all_sims))
        else:
            e_str = 0.0

        confs = [c.model_confidence for c in verifiable if c.model_confidence is not None]
        u_unc = (sum(1.0 - x for x in confs) / len(confs)) if confs else 0.5

        sup_comp = 0.60 * r_sup
        cov_comp = 0.20 * c_cov
        str_comp = 0.20 * e_str
        con_pen = 0.50 * r_con_weighted
        unc_pen = 0.10 * u_unc

        # Small penalty when retrieved sources contradict each other
        cross_pen = min(0.10, 0.05 * cross_source_conflict_count)

        raw = sup_comp + cov_comp + str_comp - con_pen - unc_pen - cross_pen

        # Ensure strongly contradicted / fabricated responses never float too high
        if fab > 0 and sup == 0:
            raw = min(raw, 0.14)
        elif con > 0 and sup == 0 and mis == 0:
            raw = min(raw, 0.28)
        elif sup == 0 and con == 0 and fab == 0 and mis == 0:
            # Purely insufficient evidence stays in unverifiable zone (25-40)
            raw = _clamp(0.15 + 0.15 * c_cov + 0.05 * e_str, 0.10, 0.38)

        score_100 = round(_clamp(raw, 0.0, 1.0) * 100.0, 1)

        explanation = (
            f"Evaluated {v_count} verifiable claim(s): {sup} supported, {con} contradicted, "
            f"{mis} misleading, {fab} fabricated, {ins} insufficient evidence"
            f"{f' ({non_fact} non-factual skipped)' if non_fact else ''}. "
            f"Contributions: support +{sup_comp*100:.1f}, coverage +{cov_comp*100:.1f}, "
            f"evidence strength +{str_comp*100:.1f}, contradiction penalty -{con_pen*100:.1f}, "
            f"uncertainty penalty -{unc_pen*100:.1f}"
            f"{f', cross-source conflict penalty -{cross_pen*100:.1f}' if cross_pen > 0 else ''} "
            f"=> {score_100:.1f}/100."
        )

        return score_100, ScoreBreakdown(
            formula=self.FORMULA_DESCRIPTION,
            total_claims=total,
            verifiable_claims=v_count,
            supported_count=sup,
            contradicted_count=con,
            insufficient_evidence_count=ins,
            misleading_count=mis,
            fabricated_count=fab,
            non_factual_count=non_fact,
            support_ratio=round(r_sup, 4),
            contradiction_ratio=round(r_con_strict, 4),
            unsupported_ratio=round(r_uns, 4),
            evidence_coverage=round(c_cov, 4),
            mean_evidence_strength=round(e_str, 4),
            mean_model_uncertainty=round(u_unc, 4),
            raw_support_component=round(sup_comp * 100.0, 2),
            coverage_component=round(cov_comp * 100.0, 2),
            strength_component=round(str_comp * 100.0, 2),
            contradiction_penalty=round((con_pen + cross_pen) * 100.0, 2),
            uncertainty_penalty=round(unc_pen * 100.0, 2),
            explanation=explanation,
        )

    def compute_hallucination_risk(
        self,
        claim_evals: List[ClaimEvaluation],
        citation_checks: List[CitationCheck],
        source_count: int,
    ) -> HallucinationRiskResult:
        verifiable = [c for c in claim_evals if c.is_verifiable]
        v_count = len(verifiable)

        if v_count == 0 or (source_count == 0 and not any(c.verdict == ClaimVerdict.FABRICATED for c in verifiable)):
            return HallucinationRiskResult(
                risk_score=None,
                risk_percentage=None,
                risk_category=RiskCategory.UNAVAILABLE,
                components={},
                explanation=(
                    "Hallucination risk cannot be estimated without both verifiable factual "
                    "claims and retrieved source evidence."
                ),
            )

        con = sum(1 for c in verifiable if c.verdict == ClaimVerdict.CONTRADICTED)
        fab = sum(1 for c in verifiable if c.verdict == ClaimVerdict.FABRICATED)
        mis = sum(1 for c in verifiable if c.verdict == ClaimVerdict.MISLEADING)
        ins = sum(1 for c in verifiable if c.verdict == ClaimVerdict.INSUFFICIENT_EVIDENCE)

        contra_term = (con + 1.2 * fab + 0.65 * mis) / v_count
        unsup_term = ins / v_count

        if citation_checks:
            invalid_cits = sum(1 for chk in citation_checks if not chk.is_valid)
            cit_term = invalid_cits / len(citation_checks)
        else:
            cit_term = 0.0

        confs = [c.model_confidence for c in verifiable if c.model_confidence is not None]
        unc_term = (sum(1.0 - x for x in confs) / len(confs)) if confs else 0.5

        components: Dict[str, float] = {
            "contradiction_fabrication_signal": round(_clamp(contra_term) * 0.45, 4),
            "unsupported_evidence_signal": round(_clamp(unsup_term) * 0.25, 4),
            "missing_or_invalid_citation_signal": round(_clamp(cit_term) * 0.15, 4),
            "model_uncertainty_signal": round(_clamp(unc_term) * 0.15, 4),
        }
        risk = round(_clamp(sum(components.values()), 0.0, 1.0), 4)

        if fab > 0 and risk < 0.72:
            risk = round(min(1.0, max(risk, 0.78)), 4)

        if risk >= 0.70:
            category = RiskCategory.CRITICAL
        elif risk >= 0.45:
            category = RiskCategory.HIGH
        elif risk >= 0.22:
            category = RiskCategory.MODERATE
        else:
            category = RiskCategory.LOW

        explanation = (
            f"Estimated hallucination risk is {risk*100:.1f}% ({category.value}), combining "
            f"contradiction/fabrication evidence ({components['contradiction_fabrication_signal']*100:.1f} pts), "
            f"unsupported claims ({components['unsupported_evidence_signal']*100:.1f} pts), "
            f"citation errors ({components['missing_or_invalid_citation_signal']*100:.1f} pts), "
            f"and NLI uncertainty ({components['model_uncertainty_signal']*100:.1f} pts). "
            "This is a heuristic risk estimate, not a statistically calibrated probability."
        )

        return HallucinationRiskResult(
            risk_score=risk,
            risk_percentage=round(risk * 100.0, 1),
            risk_category=category,
            components=components,
            explanation=explanation,
        )
