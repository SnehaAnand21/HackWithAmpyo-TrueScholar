"""Shared Integration Contract schemas (Harshini <-> Sneha).

STRICTLY matches the agreed TRUE SCHOLAR SHARED INTEGRATION CONTRACT:
- Endpoint: POST /verify
- Endpoint: GET /health
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import (
    CitationCheck,
    ContradictionSeverity,
    EvidencePassageInput,
    HallucinationRiskResult,
    ModelStatus,
    NLIProbabilities,
    ScoreBreakdown,
    StatementType,
    TrustVerdict,
    VerificationStatus,
)


class CitationMetadataInput(BaseModel):
    """Optional citation metadata supplied alongside retrieved passages."""

    citation_id: Optional[str] = None
    document_id: Optional[str] = None
    document_title: Optional[str] = None
    page_number: Optional[int] = None
    marker: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class SharedVerifyRequest(BaseModel):
    """POST /verify request schema (Shared Integration Contract)."""

    question: str = Field(..., min_length=1, description="Original student question.")
    generated_answer: str = Field(
        ..., description="AI-generated answer text to be verified."
    )
    evidence_passages: List[EvidencePassageInput] = Field(
        default_factory=list,
        description="Retrieved academic source passages with document & page metadata.",
    )
    citation_metadata: Optional[List[CitationMetadataInput]] = Field(
        default=None,
        description="Optional structured citation metadata attached by the RAG pipeline.",
    )


class SharedClaimItem(BaseModel):
    """Claim item required by the Shared Integration Contract + explainability fields."""

    claim_id: str
    text: str
    start_offset: int
    end_offset: int
    verdict: str
    evidence_ids: List[str]
    explanation: str
    # Rich explainability metadata (additive, non-breaking)
    statement_type: StatementType
    is_verifiable: bool
    requires_multi_evidence: bool = False
    support_score: float
    supporting_document: Optional[str] = None
    supporting_document_id: Optional[str] = None
    source_page: Optional[int] = None
    evidence_excerpt: Optional[str] = None
    semantic_similarity: Optional[float] = None
    nli_result: Optional[NLIProbabilities] = None
    model_confidence: Optional[float] = None
    detection_basis: str = "evidence_grounded"
    recommendation: Optional[str] = None


class SharedClaimVerdictItem(BaseModel):
    """Compact claim verdict summary entry (Module 11)."""

    claim_id: str
    verdict: str
    support_score: float
    model_confidence: Optional[float] = None
    is_verifiable: bool


class SharedSupportingEvidenceItem(BaseModel):
    """Traceable supporting or conflicting evidence excerpt (Module 11)."""

    claim_id: str
    passage_id: str
    document_id: str
    document_title: str
    page_number: Optional[int] = None
    excerpt: str
    semantic_similarity: float
    nli_label: Optional[str] = None
    nli_probabilities: Optional[NLIProbabilities] = None
    relation: str  # "supporting" | "contradicting" | "neutral"


class SharedContradictionItem(BaseModel):
    """Contradiction entry matching the Shared Integration Contract."""

    claim_id: Optional[str] = None
    evidence_id: str
    explanation: str
    # Additive detail fields (non-breaking)
    contradiction_id: str
    contradiction_type: str = "claim_to_source"
    conflicting_evidence_id: Optional[str] = None
    document_id: Optional[str] = None
    document_title: Optional[str] = None
    page_number: Optional[int] = None
    severity: ContradictionSeverity
    contradiction_score: float
    evidence_excerpt: str
    conflicting_excerpt: Optional[str] = None
    detected_signals: List[str] = Field(default_factory=list)


class SharedExplanationItem(BaseModel):
    """Structured per-claim explanation object (Modules 9 & 11)."""

    claim_id: str
    claim_text: str
    evidence_status: str
    supporting_document: Optional[str] = None
    source_page: Optional[int] = None
    evidence_excerpt: Optional[str] = None
    nli_result: Optional[NLIProbabilities] = None
    confidence: Optional[float] = None
    explanation: str


class SharedVerifyResponse(BaseModel):
    """POST /verify response schema (Shared Integration Contract)."""

    verification_id: str
    verification_status: VerificationStatus
    reliability_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    trust_verdict: TrustVerdict
    hallucination_risk: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    claims: List[SharedClaimItem]
    contradictions: List[SharedContradictionItem]
    # Module 11 rich output fields (additive, non-breaking)
    claim_verdicts: List[SharedClaimVerdictItem] = Field(default_factory=list)
    supporting_evidence: List[SharedSupportingEvidenceItem] = Field(default_factory=list)
    hallucination_risk_details: HallucinationRiskResult
    explanations: List[SharedExplanationItem] = Field(default_factory=list)
    overall_explanation: str
    contradiction_summary: str
    recommendations: List[str] = Field(default_factory=list)
    citation_checks: List[CitationCheck] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown
    original_answer: str
    processing_time_ms: float
    within_latency_budget: bool
    models_used: Dict[str, Any]


class HealthResponse(BaseModel):
    """GET /health and GET /api/v1/health response schema."""

    status: str  # "healthy" | "degraded" | "unavailable"
    service: str
    version: str
    models_available: bool
    offline_mode: bool
    device: str
    models: List[ModelStatus]
    memory_usage_mb: float
    system_memory_total_gb: float
    system_memory_available_gb: float
    latency_budget_ms: float
    trusted_reference_count: int
    timestamp: str
