"""SQLite persistence layer (zero external database dependency for offline demos)."""

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

from app.schemas.common import EvidencePassageInput, InternalVerificationResult

logger = logging.getLogger(__name__)


class VerificationDatabase:
    """Thread-safe SQLite store for audit logs, reference passages, and benchmark runs."""

    def __init__(self, db_path: Path, references_path: Optional[Path] = None) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._init_schema()
        if references_path and references_path.exists():
            self._seed_references_if_empty(references_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS verification_logs (
                    verification_id TEXT PRIMARY KEY,
                    endpoint TEXT NOT NULL,
                    question TEXT,
                    generated_answer TEXT NOT NULL,
                    verification_status TEXT NOT NULL,
                    trust_verdict TEXT NOT NULL,
                    reliability_score REAL,
                    hallucination_risk REAL,
                    total_claims INTEGER NOT NULL,
                    supported_claims INTEGER NOT NULL,
                    contradicted_claims INTEGER NOT NULL,
                    insufficient_claims INTEGER NOT NULL,
                    contradictions_count INTEGER NOT NULL,
                    source_count INTEGER NOT NULL,
                    processing_time_ms REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS trusted_references (
                    passage_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    document_title TEXT NOT NULL,
                    page_number INTEGER,
                    section TEXT,
                    text TEXT NOT NULL,
                    source_url TEXT,
                    credibility_score REAL DEFAULT 1.0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS evaluation_runs (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    dataset_size INTEGER NOT NULL,
                    accuracy REAL,
                    macro_f1 REAL,
                    hallucination_precision REAL,
                    hallucination_recall REAL,
                    hallucination_f1 REAL,
                    false_positive_rate REAL,
                    mean_latency_ms REAL,
                    p95_latency_ms REAL,
                    report_json TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_logs_created_at
                    ON verification_logs(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_logs_verdict
                    ON verification_logs(trust_verdict);
                """
            )

    def _seed_references_if_empty(self, references_path: Path) -> None:
        with self._lock, self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM trusted_references").fetchone()[0]
            if count > 0:
                return
            try:
                data = json.loads(references_path.read_text(encoding="utf-8"))
                now = datetime.now(timezone.utc).isoformat()
                rows = [
                    (
                        item["passage_id"],
                        item["document_id"],
                        item["document_title"],
                        item.get("page_number"),
                        item.get("section"),
                        item["text"],
                        item.get("source_url"),
                        item.get("credibility_score", 1.0),
                        now,
                    )
                    for item in data
                ]
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO trusted_references
                    (passage_id, document_id, document_title, page_number, section,
                     text, source_url, credibility_score, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                logger.info("Seeded %d trusted reference passages into SQLite.", len(rows))
            except Exception as exc:
                logger.warning("Could not seed trusted references: %s", exc)

    def list_references(self) -> List[EvidencePassageInput]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM trusted_references ORDER BY document_id, page_number, passage_id"
            ).fetchall()
        return [
            EvidencePassageInput(
                passage_id=r["passage_id"],
                document_id=r["document_id"],
                document_title=r["document_title"],
                page_number=r["page_number"],
                section=r["section"],
                text=r["text"],
                source_url=r["source_url"],
                credibility_score=r["credibility_score"],
            )
            for r in rows
        ]

    def add_references(self, passages: List[EvidencePassageInput]) -> int:
        now = datetime.now(timezone.utc).isoformat()
        rows = [
            (
                p.passage_id,
                p.document_id,
                p.document_title,
                p.page_number,
                p.section,
                p.text,
                p.source_url,
                p.credibility_score if p.credibility_score is not None else 0.9,
                now,
            )
            for p in passages
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO trusted_references
                (passage_id, document_id, document_title, page_number, section,
                 text, source_url, credibility_score, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def count_references(self) -> int:
        with self._lock, self._connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM trusted_references").fetchone()[0])

    def log_verification(
        self,
        endpoint: str,
        question: Optional[str],
        generated_answer: str,
        result: InternalVerificationResult,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        sb = result.score_breakdown
        payload = json.dumps(result.model_dump(mode="json"))
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO verification_logs
                (verification_id, endpoint, question, generated_answer,
                 verification_status, trust_verdict, reliability_score,
                 hallucination_risk, total_claims, supported_claims,
                 contradicted_claims, insufficient_claims, contradictions_count,
                 source_count, processing_time_ms, created_at, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.verification_id,
                    endpoint,
                    question,
                    generated_answer[:4000],
                    result.verification_status.value,
                    result.trust_verdict.value,
                    result.reliability_score,
                    result.hallucination_risk,
                    sb.total_claims,
                    sb.supported_count,
                    sb.contradicted_count,
                    sb.insufficient_evidence_count,
                    len(result.contradictions) + len(result.cross_source_contradictions),
                    result.source_count,
                    result.processing_time_ms,
                    now,
                    payload,
                ),
            )

    def get_recent_logs(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT verification_id, endpoint, question, generated_answer,
                       verification_status, trust_verdict, reliability_score,
                       hallucination_risk, total_claims, supported_claims,
                       contradicted_claims, insufficient_claims,
                       contradictions_count, source_count, processing_time_ms, created_at
                FROM verification_logs
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_analytics(self) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM verification_logs").fetchone()[0]
            if total == 0:
                return {
                    "total_verifications": 0,
                    "average_reliability_score": None,
                    "average_hallucination_risk": None,
                    "average_latency_ms": None,
                    "p95_latency_ms": None,
                    "total_contradictions_detected": 0,
                    "verdict_distribution": {},
                    "endpoint_breakdown": {},
                    "latency_budget_compliance_rate": None,
                    "recent_trend": [],
                }

            agg = conn.execute(
                """
                SELECT
                    AVG(reliability_score) AS avg_rel,
                    AVG(hallucination_risk) AS avg_risk,
                    AVG(processing_time_ms) AS avg_lat,
                    SUM(contradictions_count) AS sum_contra,
                    SUM(CASE WHEN processing_time_ms <= 10000 THEN 1 ELSE 0 END) AS within_budget
                FROM verification_logs
                """
            ).fetchone()

            verdict_rows = conn.execute(
                """
                SELECT trust_verdict, COUNT(*) AS cnt
                FROM verification_logs
                GROUP BY trust_verdict
                """
            ).fetchall()

            endpoint_rows = conn.execute(
                """
                SELECT endpoint, COUNT(*) AS cnt
                FROM verification_logs
                GROUP BY endpoint
                """
            ).fetchall()

            lat_rows = conn.execute(
                "SELECT processing_time_ms FROM verification_logs ORDER BY processing_time_ms"
            ).fetchall()
            latencies = [float(r[0]) for r in lat_rows]
            p95_idx = min(len(latencies) - 1, int(0.95 * len(latencies)))

            trend_rows = conn.execute(
                """
                SELECT verification_id, trust_verdict, reliability_score,
                       hallucination_risk, processing_time_ms, created_at
                FROM verification_logs
                ORDER BY created_at DESC
                LIMIT 20
                """
            ).fetchall()

        return {
            "total_verifications": int(total),
            "average_reliability_score": round(float(agg["avg_rel"]), 2)
            if agg["avg_rel"] is not None
            else None,
            "average_hallucination_risk": round(float(agg["avg_risk"]), 4)
            if agg["avg_risk"] is not None
            else None,
            "average_latency_ms": round(float(agg["avg_lat"]), 2)
            if agg["avg_lat"] is not None
            else None,
            "p95_latency_ms": round(latencies[p95_idx], 2),
            "total_contradictions_detected": int(agg["sum_contra"] or 0),
            "verdict_distribution": {r["trust_verdict"]: int(r["cnt"]) for r in verdict_rows},
            "endpoint_breakdown": {r["endpoint"]: int(r["cnt"]) for r in endpoint_rows},
            "latency_budget_compliance_rate": round(float(agg["within_budget"]) / float(total), 4),
            "recent_trend": [dict(r) for r in reversed(trend_rows)],
        }

    def save_evaluation_run(self, report: Dict[str, Any]) -> None:
        now = report.get("timestamp") or datetime.now(timezone.utc).isoformat()
        run_id = report.get("run_id") or f"eval_{now}"
        hal = report.get("hallucination_detection", {})
        lat = report.get("latency_ms", {})
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO evaluation_runs
                (run_id, created_at, dataset_size, accuracy, macro_f1,
                 hallucination_precision, hallucination_recall, hallucination_f1,
                 false_positive_rate, mean_latency_ms, p95_latency_ms, report_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    now,
                    report.get("dataset_size", 0),
                    report.get("overall_accuracy"),
                    report.get("macro_f1"),
                    hal.get("precision"),
                    hal.get("recall"),
                    hal.get("f1_score"),
                    hal.get("false_positive_rate"),
                    lat.get("mean"),
                    lat.get("p95"),
                    json.dumps(report),
                ),
            )

    def get_latest_evaluation(self) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT report_json FROM evaluation_runs ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        return json.loads(row["report_json"]) if row else None
