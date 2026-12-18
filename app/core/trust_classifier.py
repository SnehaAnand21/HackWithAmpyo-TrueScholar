"""Module 8: Evidence-Based Trust Classification.

Maps claim-level verification evidence and score breakdown into the five project
trust labels plus explicit unavailable state:
1. Trustworthy
2. Partially Reliable
3. Unverifiable
4. Misleading
5. Fabricated
6. Verification unavailable

Documented Decision Rules:
- Verification unavailable: models failed/missing OR verification errored.
- Unverifiable: zero verifiable factual claims, OR no retrieved evidence passages
  (without fabricated citations), OR >= 60% of verifiable claims are neutral/insufficient
  with no contradictions/fabrications.
- Fabricated: >= 1 claim meets the strict Fabricated rule AND either (fabricated ratio >= 0.5
  OR zero claims are supported), OR (fabricated_count >= 1 and contradicted_count >= 1).
- Misleading: contradicted/misleading claims exist and outweigh or seriously undermine
  supported claims (e.g., direct contradictions >= 50% of verifiable claims, or any
  contradiction with zero supported claims, or misleading >= 50%).
- Trustworthy: >= 75% of verifiable claims are supported, 0 contradicted, 0 fabricated,
  0 misleading, and reliability_score >= 65.
- Partially Reliable: mixed supported & unsupported/minor-issue claims that do not meet
  Trustworthy, Misleading, or Fabricated thresholds.
"""

from typing import Optional

from app.schemas.common import ScoreBreakdown, TrustVerdict


class TrustClassifier:
    """Applies transparent, evidence-grounded rules to assign the final Trust Verdict."""

    def classify(
        self,
        score_breakdown: ScoreBreakdown,
        reliability_score: Optional[float],
        source_count: int,
        models_available: bool,
        cross_source_conflict_count: int = 0,
    ) -> TrustVerdict:
        if not models_available:
            return TrustVerdict.UNAVAILABLE

        v = score_breakdown.verifiable_claims
        if v == 0:
            return TrustVerdict.UNVERIFIABLE

        sup = score_breakdown.supported_count
        con = score_breakdown.contradicted_count
        ins = score_breakdown.insufficient_evidence_count
        mis = score_breakdown.misleading_count
        fab = score_breakdown.fabricated_count

        if source_count == 0 and fab == 0:
            return TrustVerdict.UNVERIFIABLE

        # 1. Fabricated (strict, defensible rule — never triggered by insufficient evidence alone)
        if fab > 0 and (fab / v >= 0.5 or sup == 0 or (fab + con) / v >= 0.75):
            return TrustVerdict.FABRICATED

        # 2. Misleading (direct contradictions dominate or seriously undermine the answer)
        if (con > 0 and sup == 0) or ((con + mis + fab) / v >= 0.5):
            return TrustVerdict.MISLEADING

        if (con + fab) > 0 and (con + fab) >= sup:
            return TrustVerdict.MISLEADING

        # 3. Trustworthy (strict evidence-backed bar)
        if (
            sup / v >= 0.75
            and con == 0
            and fab == 0
            and mis == 0
            and cross_source_conflict_count == 0
            and (reliability_score is not None and reliability_score >= 65.0)
        ):
            return TrustVerdict.TRUSTWORTHY

        # 4. Unverifiable (predominantly insufficient/neutral evidence with no contradictions)
        if ins / v >= 0.60 and con == 0 and fab == 0 and sup == 0:
            return TrustVerdict.UNVERIFIABLE

        if sup == 0 and con == 0 and fab == 0 and mis == 0:
            return TrustVerdict.UNVERIFIABLE

        # 5. Mixed evidence / partial support
        return TrustVerdict.PARTIALLY_RELIABLE
