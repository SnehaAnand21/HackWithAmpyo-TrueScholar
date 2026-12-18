export type TrustVerdict =
  | "Trustworthy"
  | "Partially Reliable"
  | "Unverifiable"
  | "Misleading"
  | "Fabricated"
  | "Verification unavailable";

export interface EvidencePassage {
  passage_id: string;
  document_id: string;
  document_title: string;
  page_number?: number | null;
  text: string;
  section?: string | null;
  credibility_score?: number | null;
}

export interface NLIProbabilities {
  entailment: number;
  neutral: number;
  contradiction: number;
  predicted_label: string;
  confidence: number;
}

export interface SharedClaimItem {
  claim_id: string;
  text: string;
  start_offset: number;
  end_offset: number;
  verdict: string;
  evidence_ids: string[];
  explanation: string;
  statement_type: string;
  is_verifiable: boolean;
  requires_multi_evidence: boolean;
  support_score: number;
  supporting_document?: string | null;
  supporting_document_id?: string | null;
  source_page?: number | null;
  evidence_excerpt?: string | null;
  semantic_similarity?: number | null;
  nli_result?: NLIProbabilities | null;
  model_confidence?: number | null;
  detection_basis: string;
  recommendation?: string | null;
}

export interface SharedContradictionItem {
  contradiction_id: string;
  contradiction_type: string;
  claim_id?: string | null;
  evidence_id: string;
  conflicting_evidence_id?: string | null;
  document_id?: string | null;
  document_title?: string | null;
  page_number?: number | null;
  severity: string;
  contradiction_score: number;
  evidence_excerpt: string;
  conflicting_excerpt?: string | null;
  detected_signals: string[];
  explanation: string;
}

export interface SupportingEvidenceItem {
  claim_id: string;
  passage_id: string;
  document_id: string;
  document_title: string;
  page_number?: number | null;
  excerpt: string;
  semantic_similarity: number;
  nli_label?: string | null;
  nli_probabilities?: NLIProbabilities | null;
  relation: "supporting" | "contradicting" | "neutral";
}

export interface ScoreBreakdown {
  formula: string;
  total_claims: number;
  verifiable_claims: number;
  supported_count: number;
  contradicted_count: number;
  insufficient_evidence_count: number;
  misleading_count: number;
  fabricated_count: number;
  non_factual_count: number;
  support_ratio?: number | null;
  contradiction_ratio?: number | null;
  unsupported_ratio?: number | null;
  evidence_coverage?: number | null;
  mean_evidence_strength?: number | null;
  mean_model_uncertainty?: number | null;
  raw_support_component: number;
  coverage_component: number;
  strength_component: number;
  contradiction_penalty: number;
  uncertainty_penalty: number;
  calibration_note: string;
  explanation: string;
}

export interface HallucinationRiskDetails {
  risk_score: number | null;
  risk_percentage: number | null;
  risk_category: string;
  components: Record<string, number>;
  calibration_note: string;
  explanation: string;
}

export interface CitationCheck {
  marker: string;
  matched_document_id?: string | null;
  matched_passage_id?: string | null;
  is_valid: boolean;
  reason: string;
}

export interface SharedVerifyResponse {
  verification_id: string;
  verification_status: "completed" | "insufficient_evidence" | "failed";
  reliability_score: number | null;
  trust_verdict: TrustVerdict;
  hallucination_risk: number | null;
  claims: SharedClaimItem[];
  contradictions: SharedContradictionItem[];
  supporting_evidence: SupportingEvidenceItem[];
  hallucination_risk_details: HallucinationRiskDetails;
  overall_explanation: string;
  contradiction_summary: string;
  recommendations: string[];
  citation_checks: CitationCheck[];
  score_breakdown: ScoreBreakdown;
  original_answer: string;
  processing_time_ms: number;
  within_latency_budget: boolean;
  models_used: Record<string, unknown>;
}

export interface DemoScenario {
  id: string;
  title: string;
  tag: string;
  description: string;
  question: string;
  generated_answer: string;
  evidence_passages: EvidencePassage[];
}

export interface ModelStatus {
  name: string;
  role: string;
  loaded: boolean;
  device: string;
  offline_ready: boolean;
  load_time_ms?: number | null;
  error?: string | null;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  models_available: boolean;
  offline_mode: boolean;
  device: string;
  models: ModelStatus[];
  memory_usage_mb: number;
  system_memory_total_gb: number;
  system_memory_available_gb: number;
  latency_budget_ms: number;
  trusted_reference_count: number;
  timestamp: string;
}

export interface EvaluationReport {
  run_id: string;
  timestamp: string;
  dataset_size: number;
  labels: string[];
  overall_accuracy: number;
  macro_f1: number;
  confusion_matrix: number[][];
  models: { embedding_model: string; nli_model: string; device: string };
  hallucination_detection: {
    precision: number;
    recall: number;
    f1_score: number;
    false_positive_rate: number;
    false_negative_rate: number;
    trustworthy_flagged_rate: number;
    tp: number;
    fp: number;
    tn: number;
    fn: number;
  };
  contradiction_detection: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
  };
  calibration: { brier_score: number | null; ece: number | null; note?: string };
  latency_ms: {
    mean: number;
    median_p50: number;
    p95: number;
    min: number;
    max: number;
    within_10s_budget_rate: number;
  };
  false_positives: Array<{ id: string; category: string; expected: string; predicted: string; reliability_score: number | null; reason: string }>;
  false_negatives: Array<{ id: string; category: string; expected: string; predicted: string; reliability_score: number | null; reason: string }>;
  cases?: Array<{
    id: string;
    category: string;
    expected_verdict: string;
    predicted_verdict: string;
    reliability_score: number | null;
    processing_time_ms: number;
    correct: boolean;
  }>;
}
