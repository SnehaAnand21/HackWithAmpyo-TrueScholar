import type { SharedVerifyResponse } from "./types";

export interface PS7User {
  user_id: string;
  name: string;
  email: string;
  role: "student" | "faculty" | "admin";
  department: string;
  created_at: string;
}

export interface PS7Course {
  course_code: string;
  course_name: string;
  category: string;
  document_count: number;
  chunk_count: number;
}

export interface PS7Document {
  document_id: string;
  document_title: string;
  course_code: string;
  filename: string;
  page_count: number;
  chunk_count: number;
  uploaded_by: string;
  created_at: string;
}

export interface PS7AskResponse {
  message_id: string;
  conversation_id: string;
  question: string;
  answer: string;
  course_code?: string | null;
  citations: Array<{
    passage_id: string;
    document_id: string;
    document_title: string;
    page_number?: number | null;
    marker: string;
  }>;
  retrieved_passages: Array<{
    passage_id: string;
    document_id: string;
    document_title: string;
    page_number?: number | null;
    text: string;
    retrieval_score?: number;
    faiss_similarity?: number;
    bm25_score?: number;
  }>;
  verification: SharedVerifyResponse;
  trust_verdict: string;
  reliability_score: number | null;
  hallucination_risk: number | null;
  generator_mode: string;
  within_latency_budget: boolean;
  pipeline_timings_ms: {
    retrieval_faiss_bm25: number;
    generation: number;
    ps2_verification: number;
    total: number;
  };
}

export interface PS7ConversationSummary {
  conversation_id: string;
  title: string;
  course_code?: string | null;
  message_count: number;
  updated_at: string;
}

export interface PS7AuditRow {
  message_id: string;
  conversation_id: string;
  user_name?: string;
  user_role?: string;
  course_code?: string;
  question: string;
  answer: string;
  trust_verdict: string;
  reliability_score: number | null;
  hallucination_risk: number | null;
  latency_total_ms: number;
  generator_mode: string;
  faculty_status: string;
  faculty_note?: string | null;
  reviewed_by?: string | null;
  created_at: string;
}

export interface PS7Analytics {
  total_users: number;
  total_documents: number;
  total_chunks: number;
  total_queries: number;
  needs_faculty_review: number;
  average_reliability_score: number | null;
  average_hallucination_risk: number | null;
  average_total_latency_ms: number | null;
  verdict_distribution: Record<string, number>;
  queries_by_course: Record<string, number>;
  users_by_role: Record<string, number>;
}

const TOKEN_KEY = "truescholar_ps7_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function ps7Fetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(init.headers as Record<string, string> | undefined),
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (!(init.body instanceof FormData) && init.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`/ps7${path}`, { ...init, headers });
  if (!res.ok) {
    let msg = `PS7 request failed (${res.status})`;
    try {
      const b = await res.json();
      msg = b?.detail || b?.error?.message || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export async function ps7Health(): Promise<{
  status: string;
  faiss_chunks_indexed: number;
  llm_backend: string;
  ps2_verifier: { status: string; models_available: boolean };
}> {
  return ps7Fetch("/api/v1/health");
}

export async function ps7Login(email: string, password: string): Promise<{ access_token: string; user: PS7User }> {
  return ps7Fetch("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function ps7Register(payload: {
  name: string;
  email: string;
  password: string;
  role: "student" | "faculty" | "admin";
  department: string;
}): Promise<{ access_token: string; user: PS7User }> {
  return ps7Fetch("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function ps7Me(): Promise<{ user: PS7User }> {
  return ps7Fetch("/api/v1/auth/me");
}

export async function ps7Courses(): Promise<{ courses: PS7Course[] }> {
  return ps7Fetch("/api/v1/courses");
}

export async function ps7Documents(): Promise<{ count: number; documents: PS7Document[] }> {
  return ps7Fetch("/api/v1/documents");
}

export async function ps7UploadDocument(file: File, courseCode: string, title: string) {
  const form = new FormData();
  form.append("file", file);
  form.append("course_code", courseCode);
  if (title.trim()) form.append("document_title", title.trim());
  return ps7Fetch("/api/v1/documents/upload", { method: "POST", body: form });
}

export async function ps7DeleteDocument(docId: string) {
  return ps7Fetch(`/api/v1/documents/${docId}`, { method: "DELETE" });
}

export async function ps7Ask(payload: {
  question: string;
  course_code?: string;
  conversation_id?: string;
  simulate_hallucination?: boolean;
}): Promise<PS7AskResponse> {
  return ps7Fetch("/api/v1/ask", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function ps7Conversations(): Promise<{ conversations: PS7ConversationSummary[] }> {
  return ps7Fetch("/api/v1/conversations");
}

export async function ps7ConversationDetail(id: string): Promise<{ messages: PS7AskResponse[] }> {
  return ps7Fetch(`/api/v1/conversations/${id}`);
}

export async function ps7FacultyAudits(): Promise<{ audits: PS7AuditRow[]; analytics: PS7Analytics }> {
  return ps7Fetch("/api/v1/faculty/audits");
}

export async function ps7ReviewAudit(messageId: string, faculty_status: string, note: string) {
  return ps7Fetch(`/api/v1/faculty/audits/${messageId}/review`, {
    method: "POST",
    body: JSON.stringify({ faculty_status, note }),
  });
}

export async function ps7AdminOverview(): Promise<{
  analytics: PS7Analytics;
  ps2_health: { status: string; models_available: boolean; memory_usage_mb?: number };
  ps7_index: { faiss_chunks_indexed: number; embedding_model: string; llm_backend: string; offline_mode: boolean };
  users: PS7User[];
  documents: PS7Document[];
}> {
  return ps7Fetch("/api/v1/admin/overview");
}

export async function ps7UpdateUserRole(userId: string, role: "student" | "faculty" | "admin") {
  return ps7Fetch(`/api/v1/admin/users/${userId}/role`, {
    method: "PATCH",
    body: JSON.stringify({ role }),
  });
}
