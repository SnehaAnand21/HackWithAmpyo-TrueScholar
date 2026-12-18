"""Official HackWithAMYPO PS2 API Contract & Trust Dashboard Routes.

Implements:
- POST /api/v1/verify          (Official PS2 evaluation contract)
- GET  /api/v1/health          (Official PS2 health check)
- GET  /api/v1/sources         (Trusted local reference store)
- POST /api/v1/upload-document (PyMuPDF PDF/TXT upload -> page-referenced evidence)
- GET  /api/v1/dashboard       (Trust Dashboard aggregate payload)
- GET  /api/v1/analytics       (Faculty/Admin reliability analytics)
- GET  /api/v1/models          (Local model diagnostics)
- GET  /api/v1/demo-scenarios  (Curated live Final Round demo scenarios)
- GET  /api/v1/evaluation      (Latest REAL scikit-learn benchmark report)
"""

import json
from typing import List, Optional

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from app.api.errors import build_error_payload
from app.api.shared_routes import build_health_response
from app.schemas.common import (
    ClaimVerdict,
    EvidencePassageInput,
    TrustVerdict,
    VerificationStatus,
)
from app.schemas.ps2_contract import PS2FlaggedSpan, PS2VerifyRequest, PS2VerifyResponse
from app.schemas.shared_contract import HealthResponse
from app.storage.document_parser import parse_uploaded_file

router = APIRouter(prefix="/api/v1", tags=["PS2 Evaluation & Trust Dashboard API"])


def _verdict_to_ps2_slug(v: TrustVerdict) -> str:
    return {
        TrustVerdict.TRUSTWORTHY: "trustworthy",
        TrustVerdict.PARTIALLY_RELIABLE: "partially_reliable",
        TrustVerdict.UNVERIFIABLE: "unverifiable",
        TrustVerdict.MISLEADING: "misleading",
        TrustVerdict.FABRICATED: "fabricated",
        TrustVerdict.UNAVAILABLE: "verification_unavailable",
    }.get(v, "verification_unavailable")


@router.get("/health", response_model=HealthResponse, summary="PS2 service health check")
async def ps2_health(request: Request) -> HealthResponse:
    return build_health_response(request)


@router.post(
    "/verify",
    response_model=PS2VerifyResponse,
    summary="Verify AI response (Official HackWithAMYPO PS2 Contract)",
)
async def ps2_verify(payload: PS2VerifyRequest, request: Request):
    model_manager = request.app.state.model_manager
    if not model_manager.is_ready:
        return JSONResponse(
            status_code=503,
            content=build_error_payload(
                code="MODEL_UNAVAILABLE",
                message="Local open-weight verification models are unavailable.",
                detail=[m.model_dump() for m in model_manager.get_model_statuses()],
            ),
        )

    db = request.app.state.db
    pipeline = request.app.state.pipeline

    passages: List[EvidencePassageInput] = []
    if payload.source_context:
        for idx, ctx in enumerate(payload.source_context, start=1):
            text = (ctx or "").strip()
            if not text:
                continue
            passages.append(
                EvidencePassageInput(
                    passage_id=f"CTX-{idx:03d}",
                    document_id=f"SOURCE-{idx:03d}",
                    document_title=f"Provided Reference #{idx}",
                    page_number=1,
                    text=text,
                )
            )
    elif payload.use_reference_store:
        passages = db.list_references()

    internal = pipeline.verify(
        question=payload.question or "Verify this AI-generated educational response.",
        generated_answer=payload.response_text,
        evidence_passages=passages,
        check_cross_source=bool(payload.source_context),
    )
    db.log_verification(
        endpoint="POST /api/v1/verify",
        question=payload.question,
        generated_answer=payload.response_text,
        result=internal,
    )

    if internal.verification_status == VerificationStatus.FAILED:
        return JSONResponse(
            status_code=503,
            content=build_error_payload(
                code="INTERNAL_ERROR",
                message=internal.error_message or "Verification failed.",
            ),
        )

    flagged_spans: List[PS2FlaggedSpan] = []
    confs: List[float] = []
    used_ids: set[str] = set()
    for c in internal.claims:
        if c.model_confidence is not None and c.is_verifiable:
            confs.append(c.model_confidence)
        for eid in c.evidence_ids:
            used_ids.add(eid)
        if c.verdict in {
            ClaimVerdict.CONTRADICTED,
            ClaimVerdict.MISLEADING,
            ClaimVerdict.FABRICATED,
            ClaimVerdict.INSUFFICIENT_EVIDENCE,
        }:
            orig_span = payload.response_text[c.start_offset : c.end_offset] or c.text
            flagged_spans.append(
                PS2FlaggedSpan(
                    text=orig_span,
                    reason=c.explanation,
                    start_offset=c.start_offset,
                    end_offset=c.end_offset,
                    claim_id=c.claim_id,
                    verdict=c.verdict.value,
                    evidence_excerpt=c.evidence_excerpt,
                    document_title=c.supporting_document,
                    page_number=c.source_page,
                )
            )

    rel_01 = (
        round(internal.reliability_score / 100.0, 4)
        if internal.reliability_score is not None
        else None
    )
    avg_conf = round(sum(confs) / len(confs), 4) if confs else None
    used_passages = [p for p in passages if p.passage_id in used_ids][:6]

    return PS2VerifyResponse(
        verification_id=internal.verification_id,
        verification_status=internal.verification_status.value,
        reliability_score=rel_01,
        reliability_score_100=internal.reliability_score,
        hallucination_probability=internal.hallucination_risk,
        confidence_score=avg_conf,
        verdict=_verdict_to_ps2_slug(internal.trust_verdict),
        trust_verdict_display=internal.trust_verdict.value,
        flagged_spans=flagged_spans,
        contradictions_count=len(internal.contradictions)
        + len(internal.cross_source_contradictions),
        overall_explanation=internal.overall_explanation,
        recommendations=internal.recommendations,
        score_breakdown=internal.score_breakdown,
        source_passages_used=used_passages,
        processing_time_ms=internal.processing_time_ms,
        within_latency_budget=internal.within_latency_budget,
        models_used=internal.models_used,
    )


@router.get("/sources", summary="List trusted academic reference passages")
async def list_sources(request: Request):
    db = request.app.state.db
    refs = db.list_references()
    return {"count": len(refs), "sources": [r.model_dump() for r in refs]}


@router.post("/upload-document", summary="Extract page-referenced passages from PDF/TXT/MD")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    document_title: Optional[str] = Form(default=None),
    save_to_store: bool = Form(default=False),
):
    content = await file.read()
    if not content:
        return JSONResponse(
            status_code=400,
            content=build_error_payload("UNSUPPORTED_FILE", "Uploaded file is empty."),
        )
    try:
        passages = parse_uploaded_file(
            filename=file.filename or "document.txt",
            content=content,
            document_title=document_title,
        )
    except ValueError as exc:
        return JSONResponse(
            status_code=400,
            content=build_error_payload("UNSUPPORTED_FILE", str(exc)),
        )

    if save_to_store and passages:
        request.app.state.db.add_references(passages)

    return {
        "filename": file.filename,
        "passage_count": len(passages),
        "saved_to_store": save_to_store,
        "passages": [p.model_dump() for p in passages],
    }


@router.get("/analytics", summary="Aggregate verification analytics")
async def get_analytics(request: Request):
    return request.app.state.db.get_analytics()


@router.get("/dashboard", summary="Trust Dashboard summary payload")
async def get_dashboard(request: Request, limit: int = 20):
    db = request.app.state.db
    return {
        "health": build_health_response(request).model_dump(),
        "analytics": db.get_analytics(),
        "recent_verifications": db.get_recent_logs(limit=limit),
        "latest_evaluation": db.get_latest_evaluation(),
    }


@router.get("/models", summary="Detailed local model availability and footprint")
async def get_models(request: Request):
    mm = request.app.state.model_manager
    rss_mb, total_gb, avail_gb = mm.get_memory_info()
    return {
        "models_available": mm.is_ready,
        "device": mm.settings.device,
        "offline_mode": mm.settings.hf_local_only,
        "process_memory_mb": rss_mb,
        "system_memory_total_gb": total_gb,
        "system_memory_available_gb": avail_gb,
        "models": [m.model_dump() for m in mm.get_model_statuses()],
    }


@router.get("/demo-scenarios", summary="Pre-built Final Round live demo scenarios")
async def get_demo_scenarios(request: Request):
    path = request.app.state.settings.resolve_path(
        request.app.state.settings.demo_scenarios_path
    )
    if not path.exists():
        return {"scenarios": []}
    return {"scenarios": json.loads(path.read_text(encoding="utf-8"))}


@router.get("/evaluation", summary="Latest real scikit-learn benchmark evaluation report")
async def get_evaluation(request: Request):
    settings = request.app.state.settings
    report = request.app.state.db.get_latest_evaluation()
    if report is None:
        report_file = settings.resolve_path(settings.reports_dir) / "evaluation_report.json"
        if report_file.exists():
            report = json.loads(report_file.read_text(encoding="utf-8"))
    if report is None:
        return {
            "available": False,
            "message": (
                "No benchmark evaluation report has been generated yet. "
                "Run: python -m app.evaluation.run_benchmark"
            ),
        }
    return {"available": True, "report": report}
