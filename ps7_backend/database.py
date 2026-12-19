"""SQLite persistence for PS7: users, courses, documents, chunks, chat history, and faculty audits."""

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

from ps7_backend.auth import hash_password

logger = logging.getLogger(__name__)


DEFAULT_COURSES = [
    ("CS101", "Introduction to Python Programming", "Core CS"),
    ("DSA201", "Data Structures & Algorithms", "Core CS"),
    ("DBMS301", "Database Management Systems", "Core CS"),
    ("OS204", "Operating Systems Concepts", "Systems"),
    ("NET302", "Computer Networks", "Systems"),
    ("ML401", "Applied Machine Learning", "AI & Data"),
    ("SEC305", "Information Security Essentials", "Security"),
    ("ACAD2026", "Easwari Engineering College Policies", "Institutional"),
]


class PS7Database:
    """Thread-safe SQLite database powering PS7 Local RAG & Role-Based Portals."""

    def __init__(self, db_path: Path, seed_refs_path: Optional[Path] = None) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        self._init_schema()
        self._seed_demo_accounts()
        self._seed_courses()
        if seed_refs_path and seed_refs_path.exists():
            self._seed_knowledge_base(seed_refs_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('student', 'faculty', 'admin')),
                    department TEXT DEFAULT 'Information Technology',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS courses (
                    course_code TEXT PRIMARY KEY,
                    course_name TEXT NOT NULL,
                    category TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    document_title TEXT NOT NULL,
                    course_code TEXT,
                    filename TEXT,
                    page_count INTEGER DEFAULT 1,
                    chunk_count INTEGER DEFAULT 0,
                    uploaded_by TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    passage_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    document_title TEXT NOT NULL,
                    course_code TEXT,
                    page_number INTEGER,
                    section TEXT,
                    text TEXT NOT NULL,
                    credibility_score REAL DEFAULT 1.0,
                    FOREIGN KEY(document_id) REFERENCES documents(document_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    course_code TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    message_id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    course_code TEXT,
                    citations_json TEXT NOT NULL,
                    retrieved_passages_json TEXT NOT NULL,
                    verification_json TEXT,
                    trust_verdict TEXT,
                    reliability_score REAL,
                    hallucination_risk REAL,
                    latency_total_ms REAL,
                    latency_retrieval_ms REAL,
                    latency_generation_ms REAL,
                    latency_verification_ms REAL,
                    generator_mode TEXT,
                    faculty_status TEXT DEFAULT 'pending_none',
                    faculty_note TEXT,
                    reviewed_by TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(conversation_id) REFERENCES conversations(conversation_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_messages_verdict ON messages(trust_verdict);
                """
            )

    def _seed_demo_accounts(self) -> None:
        now = datetime.now(timezone.utc).isoformat()
        demo_users = [
            ("USR-STU-01", "Student Demo (Team Pacers)", "student@truescholar.edu", "student123", "student", "IT — III Year"),
            ("USR-FAC-01", "Dr. Kavitha (Faculty)", "faculty@truescholar.edu", "faculty123", "faculty", "Information Technology"),
            ("USR-ADM-01", "Admin Controller", "admin@truescholar.edu", "admin123", "admin", "Academic Systems"),
        ]
        with self._lock, self._connect() as conn:
            for uid, name, email, pw, role, dept in demo_users:
                exists = conn.execute(
                    "SELECT 1 FROM users WHERE email = ?", (email,)
                ).fetchone()
                if not exists:
                    conn.execute(
                        """
                        INSERT INTO users (user_id, name, email, password_hash, role, department, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (uid, name, email, hash_password(pw), role, dept, now),
                    )

    def _seed_courses(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executemany(
                "INSERT OR IGNORE INTO courses (course_code, course_name, category) VALUES (?, ?, ?)",
                DEFAULT_COURSES,
            )

    def _infer_course_code(self, doc_id: str) -> str:
        upper = doc_id.upper()
        for code, _, _ in DEFAULT_COURSES:
            if code in upper:
                return code
        if "PY101" in upper:
            return "CS101"
        if "AI412" in upper:
            return "ML401"
        return "ACAD2026"

    def _seed_knowledge_base(self, seed_refs_path: Path) -> None:
        with self._lock, self._connect() as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            if cnt > 0:
                return
            refs = json.loads(seed_refs_path.read_text(encoding="utf-8"))
            now = datetime.now(timezone.utc).isoformat()
            docs: Dict[str, Dict[str, Any]] = {}
            for r in refs:
                did = r["document_id"]
                if did not in docs:
                    docs[did] = {
                        "document_id": did,
                        "document_title": r["document_title"],
                        "course_code": self._infer_course_code(did),
                        "pages": set(),
                        "chunks": 0,
                    }
                if r.get("page_number"):
                    docs[did]["pages"].add(int(r["page_number"]))
                docs[did]["chunks"] += 1

            for d in docs.values():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO documents
                    (document_id, document_title, course_code, filename, page_count, chunk_count, uploaded_by, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        d["document_id"],
                        d["document_title"],
                        d["course_code"],
                        f"{d['document_id']}.pdf",
                        max(d["pages"]) if d["pages"] else 1,
                        d["chunks"],
                        "USR-FAC-01",
                        now,
                    ),
                )

            for r in refs:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO chunks
                    (passage_id, document_id, document_title, course_code, page_number, section, text, credibility_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r["passage_id"],
                        r["document_id"],
                        r["document_title"],
                        self._infer_course_code(r["document_id"]),
                        r.get("page_number", 1),
                        r.get("section"),
                        r["text"],
                        r.get("credibility_score", 1.0),
                    ),
                )
            logger.info("Seeded %d documents and %d chunks into PS7 DB.", len(docs), len(refs))

    # --- Users ---
    def create_user(self, name: str, email: str, password: str, role: str, department: str) -> Dict[str, Any]:
        uid = f"USR-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, name, email, password_hash, role, department, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (uid, name, email.lower().strip(), hash_password(password), role, department, now),
            )
        return self.get_user_by_id(uid)  # type: ignore

    def get_user_by_email(self, email: str, include_hash: bool = False) -> Optional[Dict[str, Any]]:
        cols = "*" if include_hash else "user_id, name, email, role, department, created_at"
        with self._lock, self._connect() as conn:
            row = conn.execute(
                f"SELECT {cols} FROM users WHERE email = ?", (email.lower().strip(),)
            ).fetchone()
        return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, name, email, role, department, created_at FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_users(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT user_id, name, email, role, department, created_at FROM users ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def update_user_role(self, user_id: str, new_role: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "UPDATE users SET role = ? WHERE user_id = ?", (new_role, user_id)
            )
            return cur.rowcount > 0

    # --- Courses & Documents ---
    def list_courses(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT c.course_code, c.course_name, c.category,
                       COUNT(DISTINCT d.document_id) AS document_count,
                       COUNT(DISTINCT ch.passage_id) AS chunk_count
                FROM courses c
                LEFT JOIN documents d ON d.course_code = c.course_code
                LEFT JOIN chunks ch ON ch.course_code = c.course_code
                GROUP BY c.course_code
                ORDER BY c.course_code
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def list_documents(self, course_code: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if course_code:
                rows = conn.execute(
                    "SELECT * FROM documents WHERE course_code = ? ORDER BY created_at DESC",
                    (course_code,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM documents ORDER BY created_at DESC"
                ).fetchall()
        return [dict(r) for r in rows]

    def add_document_with_chunks(
        self,
        document_id: str,
        document_title: str,
        course_code: str,
        filename: str,
        page_count: int,
        uploaded_by: str,
        chunks: List[Dict[str, Any]],
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO documents
                (document_id, document_title, course_code, filename, page_count, chunk_count, uploaded_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    document_title,
                    course_code,
                    filename,
                    page_count,
                    len(chunks),
                    uploaded_by,
                    now,
                ),
            )
            conn.executemany(
                """
                INSERT OR REPLACE INTO chunks
                (passage_id, document_id, document_title, course_code, page_number, section, text, credibility_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        c["passage_id"],
                        document_id,
                        document_title,
                        course_code,
                        c.get("page_number", 1),
                        c.get("section"),
                        c["text"],
                        c.get("credibility_score", 0.95),
                    )
                    for c in chunks
                ],
            )

    def delete_document(self, document_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
            return cur.rowcount > 0

    def list_all_chunks(self, course_code: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if course_code:
                rows = conn.execute(
                    "SELECT * FROM chunks WHERE course_code = ? ORDER BY document_id, page_number, passage_id",
                    (course_code,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM chunks ORDER BY document_id, page_number, passage_id"
                ).fetchall()
        return [dict(r) for r in rows]

    # --- Conversations & Messages ---
    def ensure_conversation(
        self, user_id: str, question: str, course_code: Optional[str], conversation_id: Optional[str]
    ) -> str:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            if conversation_id:
                row = conn.execute(
                    "SELECT conversation_id FROM conversations WHERE conversation_id = ?",
                    (conversation_id,),
                ).fetchone()
                if row:
                    conn.execute(
                        "UPDATE conversations SET updated_at = ? WHERE conversation_id = ?",
                        (now, conversation_id),
                    )
                    return conversation_id
            cid = conversation_id or f"CONV-{uuid.uuid4().hex[:8].upper()}"
            title = (question[:60] + "...") if len(question) > 60 else question
            conn.execute(
                """
                INSERT INTO conversations (conversation_id, user_id, title, course_code, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cid, user_id, title, course_code, now, now),
            )
            return cid

    def save_message(self, msg: Dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        verdict = msg.get("trust_verdict")
        fac_status = (
            "needs_review"
            if verdict in {"Misleading", "Fabricated", "Partially Reliable", "Unverifiable"}
            else "approved_auto"
        )
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO messages (
                    message_id, conversation_id, user_id, question, answer, course_code,
                    citations_json, retrieved_passages_json, verification_json,
                    trust_verdict, reliability_score, hallucination_risk,
                    latency_total_ms, latency_retrieval_ms, latency_generation_ms,
                    latency_verification_ms, generator_mode, faculty_status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    msg["message_id"],
                    msg["conversation_id"],
                    msg["user_id"],
                    msg["question"],
                    msg["answer"],
                    msg.get("course_code"),
                    json.dumps(msg.get("citations", [])),
                    json.dumps(msg.get("retrieved_passages", [])),
                    json.dumps(msg.get("verification")),
                    verdict,
                    msg.get("reliability_score"),
                    msg.get("hallucination_risk"),
                    msg.get("latency_total_ms"),
                    msg.get("latency_retrieval_ms"),
                    msg.get("latency_generation_ms"),
                    msg.get("latency_verification_ms"),
                    msg.get("generator_mode"),
                    fac_status,
                    now,
                ),
            )

    def list_conversations(self, user_id: str, include_all: bool = False) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if include_all:
                rows = conn.execute(
                    """
                    SELECT c.*, COUNT(m.message_id) AS message_count
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.conversation_id
                    GROUP BY c.conversation_id
                    ORDER BY c.updated_at DESC
                    LIMIT 50
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT c.*, COUNT(m.message_id) AS message_count
                    FROM conversations c
                    LEFT JOIN messages m ON m.conversation_id = c.conversation_id
                    WHERE c.user_id = ?
                    GROUP BY c.conversation_id
                    ORDER BY c.updated_at DESC
                    LIMIT 50
                    """,
                    (user_id,),
                ).fetchall()
        return [dict(r) for r in rows]

    def get_conversation_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conversation_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["citations"] = json.loads(d.pop("citations_json"))
            d["retrieved_passages"] = json.loads(d.pop("retrieved_passages_json"))
            d["verification"] = json.loads(d.pop("verification_json")) if d.get("verification_json") else None
            out.append(d)
        return out

    def list_audits(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT m.message_id, m.conversation_id, u.name AS user_name, u.role AS user_role,
                       m.course_code, m.question, m.answer, m.trust_verdict,
                       m.reliability_score, m.hallucination_risk, m.latency_total_ms,
                       m.generator_mode, m.faculty_status, m.faculty_note, m.reviewed_by,
                       m.created_at
                FROM messages m
                LEFT JOIN users u ON u.user_id = m.user_id
                ORDER BY m.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def update_audit_review(
        self, message_id: str, faculty_status: str, note: str, reviewer_name: str
    ) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE messages
                SET faculty_status = ?, faculty_note = ?, reviewed_by = ?
                WHERE message_id = ?
                """,
                (faculty_status, note, reviewer_name, message_id),
            )
            return cur.rowcount > 0

    def get_platform_analytics(self) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            docs_cnt = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunks_cnt = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            msgs_cnt = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            needs_rev = conn.execute(
                "SELECT COUNT(*) FROM messages WHERE faculty_status = 'needs_review'"
            ).fetchone()[0]
            agg = conn.execute(
                """
                SELECT AVG(reliability_score) AS avg_rel,
                       AVG(hallucination_risk) AS avg_risk,
                       AVG(latency_total_ms) AS avg_lat
                FROM messages
                """
            ).fetchone()
            verdicts = conn.execute(
                "SELECT trust_verdict, COUNT(*) AS cnt FROM messages WHERE trust_verdict IS NOT NULL GROUP BY trust_verdict"
            ).fetchall()
            courses = conn.execute(
                "SELECT COALESCE(course_code, 'General') AS course_code, COUNT(*) AS cnt FROM messages GROUP BY course_code"
            ).fetchall()
            roles = conn.execute(
                "SELECT role, COUNT(*) AS cnt FROM users GROUP BY role"
            ).fetchall()
        return {
            "total_users": int(users_cnt),
            "total_documents": int(docs_cnt),
            "total_chunks": int(chunks_cnt),
            "total_queries": int(msgs_cnt),
            "needs_faculty_review": int(needs_rev),
            "average_reliability_score": round(float(agg["avg_rel"]), 2) if agg["avg_rel"] is not None else None,
            "average_hallucination_risk": round(float(agg["avg_risk"]), 4) if agg["avg_risk"] is not None else None,
            "average_total_latency_ms": round(float(agg["avg_lat"]), 1) if agg["avg_lat"] is not None else None,
            "verdict_distribution": {r["trust_verdict"]: int(r["cnt"]) for r in verdicts},
            "queries_by_course": {r["course_code"]: int(r["cnt"]) for r in courses},
            "users_by_role": {r["role"]: int(r["cnt"]) for r in roles},
        }
