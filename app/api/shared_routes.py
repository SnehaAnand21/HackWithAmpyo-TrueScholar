"""Shared Integration Contract Routes (Harshini <-> Sneha).

Endpoints:
- POST /verify  (Shared Contract)
- GET  /health  (Shared Contract + Model availability reporting)
"""

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.api.errors import build_error_payload
from app.schemas.common import InternalVerificationResult, VerificationStatus
from app.schemas.shared_contract import (
    HealthResponse,
    SharedClaimItem,
    SharedClaimVerdictItem,
    SharedContradictionItem,
    SharedExplanationItem,
    SharedSupportingEvidenceItem,
    SharedVerifyRequest,
    SharedVerifyResponse,
)

router = APIRouter(tags=["Shared Integration Contract"])


def build_health_response(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    model_manager = request.app.state.model_manager
    db = request.app.state.db
    rss_mb, total_gb, avail_gb = model_manager.get_memory_info()
    models_ok = model_manager.is_ready
    status = "healthy" if models_ok else "degraded"
    return HealthResponse(
        status=status,
        service=settings.app_name,
        version=settings.app_version,
        models_available=models_ok,
        offline_mode=settings.hf_local_only,
        device=settings.device,
        models=model_manager.get_model_statuses(),
        memory_usage_mb=rss_mb,
        system_memory_total_gb=total_gb,
        system_memory_available_gb=avail_gb,
        latency_budget_ms=settings.latency_budget_ms,
        trusted_reference_count=db.count_references(),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


def project_to_shared_response(
    internal: InternalVerificationResult,
    original_answer: str,
) -> SharedVerifyResponse:
    claims_out: List[SharedClaimItem] = []
    claim_verdicts: List[SharedClaimVerdictItem] = []
    supporting_evidence: List[SharedSupportingEvidenceItem] = []
    explanations: List[SharedExplanationItem] = []

    for c in internal.claims:
        claims_out.append(
            SharedClaimItem(
                claim_id=c.claim_id,
                text=c.text,
                start_offset=c.start_offset,
                end_offset=c.end_offset,
                verdict=c.verdict.value,
                evidence_ids=c.evidence_ids,
                explanation=c.explanation,
                statement_type=c.statement_type,
                is_verifiable=c.is_verifiable,
                requires_multi_evidence=c.requires_multi_evidence,
                support_score=c.support_score,
                supporting_document=c.supporting_document,
                supporting_document_id=c.supporting_document_id,
                source_page=c.source_page,
                evidence_excerpt=c.evidence_excerpt,
                semantic_similarity=c.semantic_similarity,
                nli_result=c.nli_result,
                model_confidence=c.model_confidence,
                detection_basis=c.detection_basis,
                recommendation=c.recommendation,
            )
        )
        claim_verdicts.append(
            SharedClaimVerdictItem(
                claim_id=c.claim_id,
                verdict=c.verdict.value,
                support_score=c.support_score,
                model_confidence=c.model_confidence,
                is_verifiable=c.is_verifiable,
            )
        )
        explanations.append(
            SharedExplanationItem(
                claim_id=c.claim_id,
                claim_text=c.text,
                evidence_status=c.verdict.value,
                supporting_document=c.supporting_document,
                source_page=c.source_page,
                evidence_excerpt=c.evidence_excerpt,
                nli_result=c.nli_result,
                confidence=c.model_confidence,
                explanation=c.explanation,
            )
        )
        for ev in c.matched_evidence:
            if not ev.is_relevant:
                continue
            relation = "neutral"
            if ev.nli:
                if ev.nli.predicted_label == "entailment":
                    relation = "supporting"
                elif ev.nli.predicted_label == "contradiction" or ev.numeric_conflicts:
                    relation = "contradicting"
            elif ev.numeric_conflicts:
                relation = "contradicting"
            supporting_evidence.append(
                SharedSupportingEvidenceItem(
                    claim_id=c.claim_id,
                    passage_id=ev.passage_id,
                    document_id=ev.document_id,
                    document_title=ev.document_title,
                    page_number=ev.page_number,
                    excerpt=ev.excerpt,
                    semantic_similarity=ev.semantic_similarity,
                    nli_label=ev.nli.predicted_label if ev.nli else None,
                    nli_probabilities=ev.nli,
                    relation=relation,
                )
            )

    contradictions_out: List[SharedContradictionItem] = []
    for rec in list(internal.contradictions) + list(internal.cross_source_contradictions):
        contradictions_out.append(
            SharedContradictionItem(
                claim_id=rec.claim_id,
                evidence_id=rec.evidence_id,
                explanation=rec.explanation,
                contradiction_id=rec.contradiction_id,
                contradiction_type=rec.contradiction_type,
                conflicting_evidence_id=rec.conflicting_evidence_id,
                document_id=rec.document_id,
                document_title=rec.document_title,
                page_number=rec.page_number,
                severity=rec.severity,
                contradiction_score=rec.contradiction_score,
                evidence_excerpt=rec.evidence_excerpt,
                conflicting_excerpt=rec.conflicting_excerpt,
                detected_signals=rec.detected_signals,
            )
        )

    return SharedVerifyResponse(
        verification_id=internal.verification_id,
        verification_status=internal.verification_status,
        reliability_score=internal.reliability_score,
        trust_verdict=internal.trust_verdict,
        hallucination_risk=internal.hallucination_risk,
        claims=claims_out,
        contradictions=contradictions_out,
        claim_verdicts=claim_verdicts,
        supporting_evidence=supporting_evidence,
        hallucination_risk_details=internal.hallucination_risk_details,
        explanations=explanations,
        overall_explanation=internal.overall_explanation,
        contradiction_summary=internal.contradiction_summary,
        recommendations=internal.recommendations,
        citation_checks=internal.citation_checks,
        score_breakdown=internal.score_breakdown,
        original_answer=original_answer,
        processing_time_ms=internal.processing_time_ms,
        within_latency_budget=internal.within_latency_budget,
        models_used=internal.models_used,
    )


@router.get("/health", response_model=HealthResponse, summary="Service and model health check")
async def health_check(request: Request) -> HealthResponse:
    """Reports service readiness, local model availability, memory footprint, and offline status."""
    return build_health_response(request)


@router.post(
    "/verify",
    response_model=SharedVerifyResponse,
    summary="Verify AI-generated answer (Shared Integration Contract)",
)
async def verify_shared(payload: SharedVerifyRequest, request: Request):
    """Primary endpoint for Harshini's FastAPI backend (TrueScholar Shared Contract)."""
    model_manager = request.app.state.model_manager
    if not model_manager.is_ready:
        return JSONResponse(
            status_code=503,
            content=build_error_payload(
                code="MODEL_UNAVAILABLE",
                message=(
                    "Local verification models are not loaded. "
                    "Do not treat unverified answers as trustworthy."
                ),
                detail=[m.model_dump() for m in model_manager.get_model_statuses()],
            ),
        )

    pipeline = request.app.state.pipeline
    db = request.app.state.db

    internal = pipeline.verify(
        question=payload.question,
        generated_answer=payload.generated_answer,
        evidence_passages=payload.evidence_passages,
        check_cross_source=True,
    )
    db.log_verification(
        endpoint="POST /verify",
        question=payload.question,
        generated_answer=payload.generated_answer,
        result=internal,
    )

    if internal.verification_status == VerificationStatus.FAILED:
        return JSONResponse(
            status_code=503,
            content=build_error_payload(
                code="INTERNAL_ERROR",
                message=internal.error_message or "Verification failed.",
                detail={"verification_id": internal.verification_id},
            ),
        )

    return project_to_shared_response(internal, payload.generated_answer)
