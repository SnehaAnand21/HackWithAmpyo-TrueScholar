"""Internal domain schemas shared across verification pipeline modules."""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class StatementType(str, Enum):
    """Distinguishes factual assertions from other statement types."""

    FACTUAL = "factual"
    CONVERSATIONAL = "conversational"
    OPINION = "opinion"
    ASSUMPTION = "assumption"
    INFERENCE = "inference"


class ClaimVerdict(str, Enum):
    """Claim-level verification status (Module 5)."""

    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    MISLEADING = "misleading"
    FABRICATED = "fabricated"
    NOT_APPLICABLE = "not_applicable"  # non-factual conversational / opinion


class TrustVerdict(str, Enum):
    """Five project trust verdicts + explicit unavailable status (Module 8)."""

    TRUSTWORTHY = "Trustworthy"
    PARTIALLY_RELIABLE = "Partially Reliable"
    UNVERIFIABLE = "Unverifiable"
    MISLEADING = "Misleading"
    FABRICATED = "Fabricated"
    UNAVAILABLE = "Verification unavailable"


class RiskCategory(str, Enum):
    """Hallucination risk bands (Module 10)."""

    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    CRITICAL = "Critical"
    UNAVAILABLE = "Unavailable"


class ContradictionSeverity(str, Enum):
    """Severity of detected contradictions (Module 6)."""

    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class VerificationStatus(str, Enum):
    """Shared contract verification status."""

    COMPLETED = "completed"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    FAILED = "failed"


class ExtractedClaim(BaseModel):
    """An atomic statement extracted from the AI-generated answer (Module 2)."""

    claim_id: str
    text: str
    original_span: str
    start_offset: int
    end_offset: int
    statement_type: StatementType
    is_verifiable: bool
    requires_multi_evidence: bool = False
    is_multi_sentence: bool = False
    cited_markers: List[str] = Field(default_factory=list)
    entities_or_numbers: List[str] = Field(default_factory=list)
    decomposition_note: Optional[str] = None


class NLIProbabilities(BaseModel):
    """Probability distribution output by the local DeBERTa NLI model (Module 4)."""

    entailment: float = Field(ge=0.0, le=1.0)
    neutral: float = Field(ge=0.0, le=1.0)
    contradiction: float = Field(ge=0.0, le=1.0)
    predicted_label: str
    confidence: float = Field(ge=0.0, le=1.0)


class EvidencePassageInput(BaseModel):
    """Standard academic source passage structure (Shared Contract)."""

    passage_id: str = Field(..., min_length=1)
    document_id: str = Field(..., min_length=1)
    document_title: str = Field(..., min_length=1)
    page_number: Optional[int] = Field(default=None, ge=0)
    text: str = Field(..., min_length=1)
    source_url: Optional[str] = None
    section: Optional[str] = None
    credibility_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class MatchedEvidence(BaseModel):
    """Ranked candidate evidence passage matched to a specific claim (Modules 3 & 4)."""

    passage_id: str
    document_id: str
    document_title: str
    page_number: Optional[int] = None
    text: str
    excerpt: str
    semantic_similarity: float = Field(ge=0.0, le=1.0)
    lexical_overlap: float = Field(default=0.0, ge=0.0, le=1.0)
    rank: int = Field(ge=1)
    is_relevant: bool = False
    nli: Optional[NLIProbabilities] = None
    numeric_conflicts: List[str] = Field(default_factory=list)
    negation_conflict: bool = False


class CitationCheck(BaseModel):
    """Audit result for inline citations mentioned in the AI answer."""

    marker: str
    matched_document_id: Optional[str] = None
    matched_passage_id: Optional[str] = None
    is_valid: bool
    reason: str


class ContradictionRecord(BaseModel):
    """Claim-to-source or cross-source contradiction record (Module 6)."""

    contradiction_id: str
    contradiction_type: str  # "claim_to_source" | "cross_source"
    claim_id: Optional[str] = None
    evidence_id: str
    conflicting_evidence_id: Optional[str] = None
    document_id: Optional[str] = None
    document_title: Optional[str] = None
    page_number: Optional[int] = None
    claim_text: Optional[str] = None
    evidence_excerpt: str
    conflicting_excerpt: Optional[str] = None
    contradiction_score: float = Field(ge=0.0, le=1.0)
    severity: ContradictionSeverity
    detected_signals: List[str] = Field(default_factory=list)
    explanation: str


class ClaimEvaluation(BaseModel):
    """Full explainable evaluation for a single claim (Modules 4, 5, 9)."""

    claim_id: str
    text: str
    start_offset: int
    end_offset: int
    statement_type: StatementType
    is_verifiable: bool
    requires_multi_evidence: bool = False
    verdict: ClaimVerdict
    support_score: float = Field(ge=0.0, le=100.0)
    evidence_ids: List[str] = Field(default_factory=list)
    supporting_document: Optional[str] = None
    supporting_document_id: Optional[str] = None
    source_page: Optional[int] = None
    evidence_excerpt: Optional[str] = None
    semantic_similarity: Optional[float] = None
    nli_result: Optional[NLIProbabilities] = None
    model_confidence: Optional[float] = None
    detection_basis: str = "evidence_grounded"
    explanation: str
    recommendation: Optional[str] = None
    matched_evidence: List[MatchedEvidence] = Field(default_factory=list)


class ScoreBreakdown(BaseModel):
    """Transparent mathematical breakdown of Reliability Score (Module 7)."""

    formula: str
    total_claims: int
    verifiable_claims: int
    supported_count: int
    contradicted_count: int
    insufficient_evidence_count: int
    misleading_count: int
    fabricated_count: int
    non_factual_count: int
    support_ratio: Optional[float] = None
    contradiction_ratio: Optional[float] = None
    unsupported_ratio: Optional[float] = None
    evidence_coverage: Optional[float] = None
    mean_evidence_strength: Optional[float] = None
    mean_model_uncertainty: Optional[float] = None
    raw_support_component: float = 0.0
    coverage_component: float = 0.0
    strength_component: float = 0.0
    contradiction_penalty: float = 0.0
    uncertainty_penalty: float = 0.0
    calibration_note: str = (
        "This is a transparent evidence-based heuristic score (0-100), "
        "NOT a statistically calibrated probability of factual truth."
    )
    explanation: str


class HallucinationRiskResult(BaseModel):
    """Estimated hallucination risk metric (Module 10)."""

    risk_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    risk_percentage: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    risk_category: RiskCategory
    components: Dict[str, float] = Field(default_factory=dict)
    calibration_note: str = (
        "Estimated risk index based on claim support, contradiction evidence, "
        "missing citations, and model uncertainty; NOT a calibrated probability."
    )
    explanation: str


class ModelStatus(BaseModel):
    """Availability and resource status for a single local model."""

    name: str
    role: str
    loaded: bool
    device: str
    offline_ready: bool
    load_time_ms: Optional[float] = None
    error: Optional[str] = None


class InternalVerificationResult(BaseModel):
    """Complete output of the verification pipeline before contract projection."""

    verification_id: str
    verification_status: VerificationStatus
    reliability_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    trust_verdict: TrustVerdict
    hallucination_risk: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    hallucination_risk_details: HallucinationRiskResult
    claims: List[ClaimEvaluation]
    contradictions: List[ContradictionRecord]
    cross_source_contradictions: List[ContradictionRecord] = Field(default_factory=list)
    citation_checks: List[CitationCheck] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown
    overall_explanation: str
    recommendations: List[str] = Field(default_factory=list)
    processing_time_ms: float
    within_latency_budget: bool
    models_used: Dict[str, Any]
    source_count: int
    contradiction_summary: str
    error_message: Optional[str] = None
