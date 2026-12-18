import type {
  DemoScenario,
  EvaluationReport,
  EvidencePassage,
  HealthResponse,
  SharedVerifyResponse,
} from "./types";

async function parseJsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      msg = body?.error?.message || body?.detail || msg;
    } catch {
      // ignore parse errors
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return parseJsonOrThrow(await fetch("/health"));
}

export async function fetchDemoScenarios(): Promise<{ scenarios: DemoScenario[] }> {
  return parseJsonOrThrow(await fetch("/api/v1/demo-scenarios"));
}

export async function verifyAnswer(payload: {
  question: string;
  generated_answer: string;
  evidence_passages: EvidencePassage[];
}): Promise<SharedVerifyResponse> {
  return parseJsonOrThrow(
    await fetch("/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
  );
}

export async function uploadDocument(
  file: File,
  saveToStore = false
): Promise<{ filename: string; passage_count: number; passages: EvidencePassage[] }> {
  const form = new FormData();
  form.append("file", file);
  form.append("save_to_store", String(saveToStore));
  return parseJsonOrThrow(
    await fetch("/api/v1/upload-document", {
      method: "POST",
      body: form,
    })
  );
}

export async function fetchSources(): Promise<{ count: number; sources: EvidencePassage[] }> {
  return parseJsonOrThrow(await fetch("/api/v1/sources"));
}

export async function fetchDashboard(): Promise<{
  health: HealthResponse;
  analytics: {
    total_verifications: number;
    average_reliability_score: number | null;
    average_hallucination_risk: number | null;
    average_latency_ms: number | null;
    p95_latency_ms: number | null;
    total_contradictions_detected: number;
    verdict_distribution: Record<string, number>;
    latency_budget_compliance_rate: number | null;
    recent_trend: Array<{
      verification_id: string;
      trust_verdict: string;
      reliability_score: number | null;
      processing_time_ms: number;
      created_at: string;
    }>;
  };
  recent_verifications: Array<{
    verification_id: string;
    endpoint: string;
    question: string | null;
    generated_answer: string;
    trust_verdict: string;
    reliability_score: number | null;
    hallucination_risk: number | null;
    contradictions_count: number;
    processing_time_ms: number;
    created_at: string;
  }>;
}> {
  return parseJsonOrThrow(await fetch("/api/v1/dashboard?limit=25"));
}

export async function fetchEvaluation(): Promise<{
  available: boolean;
  message?: string;
  report?: EvaluationReport;
}> {
  return parseJsonOrThrow(await fetch("/api/v1/evaluation"));
}
