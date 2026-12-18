"""End-to-End Verification Pipeline Orchestrator.

Connects Modules 2 through 10 into a single deterministic, auditable, CPU-friendly
pipeline with strict honesty guarantees:
- Never returns dummy/fabricated verification results when ML models are unavailable.
- Never labels an answer 'Trustworthy' unless verification genuinely succeeded.
- Tracks exact latency against the 10-second hackathon SLA.
"""

import logging
import time
import uuid
from typing import Dict, List, Optional

from app.config import Settings
from app.core.claim_extractor import ClaimExtractor
from app.core.contradiction_detector import ContradictionDetector
from app.core.evidence_matcher import EvidenceMatcher
from app.core.explainability_engine import ExplainabilityEngine
from app.core.hallucination_detector import HallucinationDetector, audit_citations
from app.core.model_manager import ModelManager
from app.core.nli_engine import NLIEngine
from app.core.reliability_scorer import ReliabilityScorer
from app.core.trust_classifier import TrustClassifier
from app.schemas.common import (
    ClaimEvaluation,
    EvidencePassageInput,
    HallucinationRiskResult,
    InternalVerificationResult,
    RiskCategory,
    ScoreBreakdown,
    TrustVerdict,
    VerificationStatus,
)

logger = logging.getLogger(__name__)


class VerificationPipeline:
    """Orchestrates claim extraction, evidence matching, NLI, contradiction, scoring & XAI."""

    def __init__(
        self,
        settings: Settings,
        model_manager: ModelManager,
    ) -> None:
        self.settings = settings
        self.model_manager = model_manager
        self.claim_extractor = ClaimExtractor()
        self.evidence_matcher = EvidenceMatcher(model_manager, settings)
        self.nli_engine = NLIEngine(model_manager, settings)
        self.contradiction_detector = ContradictionDetector(self.nli_engine, settings)
        self.hallucination_detector = HallucinationDetector(self.nli_engine, settings)
        self.reliability_scorer = ReliabilityScorer()
        self.trust_classifier = TrustClassifier()
        self.explainability_engine = ExplainabilityEngine()

    def _unavailable_result(
        self,
        verification_id: str,
        start_time: float,
        reason: str,
        source_count: int,
    ) -> InternalVerificationResult:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return InternalVerificationResult(
            verification_id=verification_id,
            verification_status=VerificationStatus.FAILED,
            reliability_score=None,
            trust_verdict=TrustVerdict.UNAVAILABLE,
            hallucination_risk=None,
            hallucination_risk_details=HallucinationRiskResult(
                risk_score=None,
                risk_percentage=None,
                risk_category=RiskCategory.UNAVAILABLE,
                explanation=reason,
            ),
            claims=[],
            contradictions=[],
            cross_source_contradictions=[],
            citation_checks=[],
            score_breakdown=ScoreBreakdown(
                formula=self.reliability_scorer.FORMULA_DESCRIPTION,
                total_claims=0,
                verifiable_claims=0,
                supported_count=0,
                contradicted_count=0,
                insufficient_evidence_count=0,
                misleading_count=0,
                fabricated_count=0,
                non_factual_count=0,
                explanation=reason,
            ),
            overall_explanation=reason,
            recommendations=[
                "Ensure local models are downloaded via scripts/download_models.py.",
                "Verify GET /health reports models_available=true.",
            ],
            processing_time_ms=elapsed_ms,
            within_latency_budget=elapsed_ms <= self.settings.latency_budget_ms,
            models_used={
                "embedding_model": self.settings.embedding_model_name,
                "nli_model": self.settings.nli_model_name,
                "models_available": False,
                "device": self.settings.device,
            },
            source_count=source_count,
            contradiction_summary="Unavailable — local ML models are not loaded.",
            error_message=reason,
        )

    def verify(
        self,
        question: str,
        generated_answer: str,
        evidence_passages: List[EvidencePassageInput],
        check_cross_source: bool = True,
    ) -> InternalVerificationResult:
        """Execute full verification pipeline on an AI-generated response."""
        start_time = time.perf_counter()
        verification_id = f"VER-{uuid.uuid4().hex[:10].upper()}"
        source_count = len(evidence_passages)

        # Honest check: refuse to fabricate scores if models are missing
        if not self.model_manager.is_ready:
            return self._unavailable_result(
                verification_id=verification_id,
                start_time=start_time,
                reason=(
                    "Verification unavailable: local open-weight models "
                    f"('{self.settings.embedding_model_name}' and/or '{self.settings.nli_model_name}') "
                    "are not loaded."
                ),
                source_count=source_count,
            )

        try:
            # Module 2: Claim extraction (exact spans preserved)
            extracted_claims = self.claim_extractor.extract(
                generated_answer=generated_answer,
                question=question,
            )

            # Audit inline citation markers against retrieved passages
            citation_checks, invalid_citation_claim_ids = audit_citations(
                extracted_claims, evidence_passages
            )
            citation_by_claim: Dict[str, list] = {}
            for c in extracted_claims:
                if c.cited_markers:
                    citation_by_claim[c.claim_id] = [
                        chk for chk in citation_checks if chk.marker in c.cited_markers
                    ]

            # Module 3: Semantic evidence matching (MiniLM)
            matched_map, passage_embs = self.evidence_matcher.match_claims_to_passages(
                extracted_claims, evidence_passages
            )

            # Module 4: Natural Language Inference (DeBERTa-v3)
            claim_texts = {c.claim_id: c.text for c in extracted_claims if c.is_verifiable}
            matched_map = self.nli_engine.evaluate_matched_evidence(claim_texts, matched_map)

            # Module 6: Claim-to-source and cross-source contradiction detection
            claim_contradictions = self.contradiction_detector.detect_claim_to_source(
                extracted_claims, matched_map
            )
            cross_source_contradictions = (
                self.contradiction_detector.detect_cross_source(evidence_passages, passage_embs)
                if check_cross_source and source_count >= 2
                else []
            )
            contra_by_claim: Dict[str, list] = {}
            for rec in claim_contradictions:
                if rec.claim_id:
                    contra_by_claim.setdefault(rec.claim_id, []).append(rec)

            # Modules 5 & 9: Claim-level hallucination detection & explainability
            claim_evaluations: List[ClaimEvaluation] = []
            for claim in extracted_claims:
                ev_list = matched_map.get(claim.claim_id, [])
                c_contras = contra_by_claim.get(claim.claim_id, [])
                has_invalid_cit = claim.claim_id in invalid_citation_claim_ids

                verdict, support_score, basis, primary_ev, agg_nli = (
                    self.hallucination_detector.classify_claim(
                        claim=claim,
                        ev_list=ev_list,
                        claim_contradictions=c_contras,
                        has_invalid_citation=has_invalid_cit,
                    )
                )
                explanation, recommendation = self.explainability_engine.explain_claim(
                    claim=claim,
                    verdict=verdict,
                    detection_basis=basis,
                    primary_ev=primary_ev,
                    nli_result=agg_nli,
                    claim_contradictions=c_contras,
                    citation_checks=citation_by_claim.get(claim.claim_id, []),
                )

                # Relevant evidence IDs linked to this claim
                linked_ev_ids = [
                    e.passage_id for e in ev_list if e.is_relevant
                ]
                model_conf = agg_nli.confidence if agg_nli else None

                claim_evaluations.append(
                    ClaimEvaluation(
                        claim_id=claim.claim_id,
                        text=claim.text,
                        start_offset=claim.start_offset,
                        end_offset=claim.end_offset,
                        statement_type=claim.statement_type,
                        is_verifiable=claim.is_verifiable,
                        requires_multi_evidence=claim.requires_multi_evidence,
                        verdict=verdict,
                        support_score=support_score,
                        evidence_ids=linked_ev_ids,
                        supporting_document=primary_ev.document_title if primary_ev else None,
                        supporting_document_id=primary_ev.document_id if primary_ev else None,
                        source_page=primary_ev.page_number if primary_ev else None,
                        evidence_excerpt=primary_ev.excerpt if primary_ev else None,
                        semantic_similarity=primary_ev.semantic_similarity if primary_ev else None,
                        nli_result=agg_nli,
                        model_confidence=model_conf,
                        detection_basis=basis,
                        explanation=explanation,
                        recommendation=recommendation,
                        matched_evidence=ev_list,
                    )
                )

            # Modules 7 & 10: Transparent reliability score & hallucination risk
            reliability_score, score_breakdown = self.reliability_scorer.compute_score(
                claim_evals=claim_evaluations,
                source_count=source_count,
                cross_source_conflict_count=len(cross_source_contradictions),
            )
            hallucination_risk_details = self.reliability_scorer.compute_hallucination_risk(
                claim_evals=claim_evaluations,
                citation_checks=citation_checks,
                source_count=source_count,
            )

            # Module 8: Trust classification
            trust_verdict = self.trust_classifier.classify(
                score_breakdown=score_breakdown,
                reliability_score=reliability_score,
                source_count=source_count,
                models_available=True,
                cross_source_conflict_count=len(cross_source_contradictions),
            )

            # Overall status
            if score_breakdown.verifiable_claims == 0 or (
                source_count == 0 and score_breakdown.fabricated_count == 0
            ):
                status = VerificationStatus.INSUFFICIENT_EVIDENCE
            else:
                status = VerificationStatus.COMPLETED

            overall_exp, recs = self.explainability_engine.build_overall_summary(
                verdict=trust_verdict,
                score_breakdown=score_breakdown,
                reliability_score=reliability_score,
                contradictions=claim_contradictions,
                cross_source=cross_source_contradictions,
                citation_checks=citation_checks,
            )
            contradiction_summary = self.contradiction_detector.build_summary(
                claim_contradictions, cross_source_contradictions
            )

            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return InternalVerificationResult(
                verification_id=verification_id,
                verification_status=status,
                reliability_score=reliability_score,
                trust_verdict=trust_verdict,
                hallucination_risk=hallucination_risk_details.risk_score,
                hallucination_risk_details=hallucination_risk_details,
                claims=claim_evaluations,
                contradictions=claim_contradictions,
                cross_source_contradictions=cross_source_contradictions,
                citation_checks=citation_checks,
                score_breakdown=score_breakdown,
                overall_explanation=overall_exp,
                recommendations=recs,
                processing_time_ms=elapsed_ms,
                within_latency_budget=elapsed_ms <= self.settings.latency_budget_ms,
                models_used={
                    "embedding_model": self.settings.embedding_model_name,
                    "nli_model": self.settings.nli_model_name,
                    "models_available": True,
                    "device": self.settings.device,
                    "offline_mode": self.settings.hf_local_only,
                },
                source_count=source_count,
                contradiction_summary=contradiction_summary,
            )
        except Exception as exc:
            logger.exception("Verification pipeline error (%s): %s", verification_id, exc)
            return self._unavailable_result(
                verification_id=verification_id,
                start_time=start_time,
                reason=f"Verification failed due to an internal error: {exc}",
                source_count=source_count,
            )
