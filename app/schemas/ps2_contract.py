"""Official HackWithAMYPO PS2 Required API Contract schemas.

Matches PS2 PDF page 3 & Stage 2 Technical Documentation page 9:
- POST /api/v1/verify
  Request: { "response_text": "string", "source_context": ["string"] (optional) }
  Response: {
    "reliability_score": 0.0..1.0,
    "hallucination_probability": 0.0..1.0,
    "verdict": "trustworthy|partially_reliable|misleading|fabricated|unverifiable",
    "flagged_spans": [{ "text": "string", "reason": "string" }]
  }
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import EvidencePassageInput, ScoreBreakdown


class PS2VerifyRequest(BaseModel):
    """Official PS2 POST /api/v1/verify request payload."""

    response_text: str = Field(..., description="AI-generated response text to verify.")
    source_context: Optional[List[str]] = Field(
        default=None,
        description="Optional list of reference source passages. "
        "If omitted, checks against the local trusted reference store.",
    )
    question: Optional[str] = Field(
        default=None,
        description="Optional student question for context.",
    )
    use_reference_store: bool = Field(
        default=True,
        description="When source_context is empty, fall back to the local trusted reference store.",
    )


class PS2FlaggedSpan(BaseModel):
    """Flagged span entry per official PS2 contract (+ additive trace info)."""

    text: str
    reason: str
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    claim_id: Optional[str] = None
    verdict: Optional[str] = None
    evidence_excerpt: Optional[str] = None
    document_title: Optional[str] = None
    page_number: Optional[int] = None


class PS2VerifyResponse(BaseModel):
    """Official PS2 POST /api/v1/verify response payload."""

    verification_id: str
    verification_status: str
    reliability_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Normalized 0.0–1.0 heuristic reliability indicator (matches Stage 2 doc).",
    )
    reliability_score_100: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Equivalent 0–100 heuristic reliability score.",
    )
    hallucination_probability: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Estimated hallucination risk index (0.0–1.0); not a calibrated probability.",
    )
    confidence_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Average model confidence across evaluated claims.",
    )
    verdict: str = Field(
        description="trustworthy | partially_reliable | misleading | fabricated | unverifiable | verification_unavailable"
    )
    trust_verdict_display: str
    flagged_spans: List[PS2FlaggedSpan]
    contradictions_count: int = 0
    overall_explanation: str
    recommendations: List[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown
    source_passages_used: List[EvidencePassageInput] = Field(default_factory=list)
    processing_time_ms: float
    within_latency_budget: bool
    models_used: Dict[str, Any] = Field(default_factory=dict)
