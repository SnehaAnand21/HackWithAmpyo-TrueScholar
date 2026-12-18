"""Unit tests for Modules 7, 8, and 10: Reliability Scoring, Trust Classification & Risk."""

from app.core.reliability_scorer import ReliabilityScorer
from app.core.trust_classifier import TrustClassifier
from app.schemas.common import ClaimEvaluation, ClaimVerdict, RiskCategory, StatementType, TrustVerdict


def _make_claim(cid: str, verdict: ClaimVerdict, sim: float = 0.8, conf: float = 0.9, evid: list | None = None):
    return ClaimEvaluation(
        claim_id=cid,
        text=f"Claim {cid}",
        start_offset=0,
        end_offset=10,
        statement_type=StatementType.FACTUAL if verdict != ClaimVerdict.NOT_APPLICABLE else StatementType.CONVERSATIONAL,
        is_verifiable=verdict != ClaimVerdict.NOT_APPLICABLE,
        verdict=verdict,
        support_score=85.0 if verdict == ClaimVerdict.SUPPORTED else 20.0,
        evidence_ids=evid if evid is not None else (["E1"] if verdict != ClaimVerdict.INSUFFICIENT_EVIDENCE else []),
        semantic_similarity=sim,
        model_confidence=conf,
        explanation="test",
    )


def test_zero_verifiable_claims_returns_null_score_and_unverifiable():
    scorer = ReliabilityScorer()
    clf = TrustClassifier()
    score, sb = scorer.compute_score([_make_claim("C1", ClaimVerdict.NOT_APPLICABLE)], source_count=1)
    assert score is None
    assert sb.verifiable_claims == 0
    verdict = clf.classify(sb, score, source_count=1, models_available=True)
    assert verdict == TrustVerdict.UNVERIFIABLE


def test_models_unavailable_returns_unavailable():
    scorer = ReliabilityScorer()
    clf = TrustClassifier()
    score, sb = scorer.compute_score([_make_claim("C1", ClaimVerdict.SUPPORTED)], source_count=1)
    verdict = clf.classify(sb, score, source_count=1, models_available=False)
    assert verdict == TrustVerdict.UNAVAILABLE


def test_all_supported_is_trustworthy():
    scorer = ReliabilityScorer()
    clf = TrustClassifier()
    claims = [_make_claim("C1", ClaimVerdict.SUPPORTED, 0.85, 0.92), _make_claim("C2", ClaimVerdict.SUPPORTED, 0.80, 0.90)]
    score, sb = scorer.compute_score(claims, source_count=2)
    assert score is not None and score >= 75.0
    verdict = clf.classify(sb, score, source_count=2, models_available=True)
    assert verdict == TrustVerdict.TRUSTWORTHY
    risk = scorer.compute_hallucination_risk(claims, [], source_count=2)
    assert risk.risk_category == RiskCategory.LOW


def test_mixed_supported_and_insufficient_is_partially_reliable():
    scorer = ReliabilityScorer()
    clf = TrustClassifier()
    claims = [_make_claim("C1", ClaimVerdict.SUPPORTED, 0.82, 0.9), _make_claim("C2", ClaimVerdict.INSUFFICIENT_EVIDENCE, 0.25, 0.7, evid=[])]
    score, sb = scorer.compute_score(claims, source_count=1)
    assert score is not None
    verdict = clf.classify(sb, score, source_count=1, models_available=True)
    assert verdict == TrustVerdict.PARTIALLY_RELIABLE


def test_insufficient_only_never_classified_fabricated():
    scorer = ReliabilityScorer()
    clf = TrustClassifier()
    claims = [_make_claim("C1", ClaimVerdict.INSUFFICIENT_EVIDENCE, 0.15, 0.8, evid=[])]
    score, sb = scorer.compute_score(claims, source_count=1)
    verdict = clf.classify(sb, score, source_count=1, models_available=True)
    assert verdict == TrustVerdict.UNVERIFIABLE
    assert verdict != TrustVerdict.FABRICATED


def test_fabricated_triggers_fabricated_verdict_and_critical_risk():
    scorer = ReliabilityScorer()
    clf = TrustClassifier()
    claims = [_make_claim("C1", ClaimVerdict.FABRICATED, 0.75, 0.93)]
    score, sb = scorer.compute_score(claims, source_count=1)
    assert score is not None and score <= 15.0
    verdict = clf.classify(sb, score, source_count=1, models_available=True)
    assert verdict == TrustVerdict.FABRICATED
    risk = scorer.compute_hallucination_risk(claims, [], source_count=1)
    assert risk.risk_category == RiskCategory.CRITICAL
