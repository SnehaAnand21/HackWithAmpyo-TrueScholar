"""FastAPI Application for TrueScholar PS7 — Local Database QA, Auth, FAISS+BM25 RAG & Role Portals.

Runs on port 8000 and calls Sneha's independent PS2 Verification Engine on port 8001 (POST /verify).
"""

import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.storage.document_parser import parse_uploaded_file
from ps7_backend.auth import (
    create_access_token,
    get_current_user,
    require_roles,
    verify_password,
)
from ps7_backend.config import get_ps7_settings
from ps7_backend.database import PS7Database
from ps7_backend.generator import generate_grounded_answer
from ps7_backend.retrieval import HybridRetriever
from ps7_backend.verifier_client import PS2VerifierClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("ps7_backend")


# --- Schemas ---
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5)
    password: str = Field(..., min_length=6)
    role: str = Field(default="student", pattern="^(student|faculty|admin)$")
    department: str = Field(default="Information Technology")


class LoginRequest(BaseModel):
    email: str
    password: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    course_code: Optional[str] = None
    conversation_id: Optional[str] = None
    simulate_hallucination: bool = Field(
        default=False,
        description="Optional demo switch that mutates the draft answer to showcase PS2 hallucination catching live.",
    )


class AuditReviewRequest(BaseModel):
    faculty_status: str = Field(..., pattern="^(approved|flagged|disputed|needs_review)$")
    note: str = Field(default="")


class RoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(student|faculty|admin)$")


def create_ps7_app() -> FastAPI:
    settings = get_ps7_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("Starting %s v%s", settings.app_name, settings.app_version)
        app.state.retriever.load_embedder()
        app.state.retriever.rebuild_index(app.state.db.list_all_chunks())
        yield
        logger.info("Shutting down %s", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "TrueScholar PS7 Local Database Question Answering & Academic Portal: "
            "Student/Faculty/Admin RBAC auth, PDF ingestion, hybrid FAISS + BM25 retrieval, "
            "grounded RAG generation with citations, and automatic PS2 verification via POST /verify."
        ),
        lifespan=lifespan,
    )

    db = PS7Database(
        db_path=settings.resolve_path(settings.database_path),
        seed_refs_path=settings.resolve_path(settings.seed_references_path),
    )
    retriever = HybridRetriever(
        embedding_model_name=settings.embedding_model_name,
        faiss_index_path=settings.resolve_path(settings.faiss_index_path),
        device=settings.device,
        local_only=settings.hf_local_only,
    )
    verifier = PS2VerifierClient(
        base_url=settings.verifier_base_url,
        timeout_sec=settings.verifier_timeout_sec,
    )

    app.state.settings = settings
    app.state.db = db
    app.state.retriever = retriever
    app.state.verifier = verifier

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Health ---
    @app.get("/api/v1/health", tags=["Health"])
    async def health():
        ps2_status = await verifier.check_health()
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "status": "healthy" if retriever.embedder is not None else "degraded",
            "faiss_chunks_indexed": len(retriever.chunks),
            "vector_backend": retriever.vector_backend,
            "embedding_model": settings.embedding_model_name,
            "llm_backend": settings.llm_backend,
            "offline_mode": settings.hf_local_only,
            "ps2_verifier": {
                "url": settings.verifier_base_url,
                "status": ps2_status.get("status", "unavailable"),
                "models_available": ps2_status.get("models_available", False),
            },
        }

    # --- Auth ---
    @app.post("/api/v1/auth/register", tags=["Authentication"])
    async def register(payload: RegisterRequest):
        if db.get_user_by_email(payload.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        user = db.create_user(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            role=payload.role,
            department=payload.department,
        )
        token = create_access_token(
            user_id=user["user_id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            secret=settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
            expire_minutes=settings.jwt_expire_minutes,
        )
        return {"access_token": token, "token_type": "bearer", "user": user}

    @app.post("/api/v1/auth/login", tags=["Authentication"])
    async def login(payload: LoginRequest):
        record = db.get_user_by_email(payload.email, include_hash=True)
        if not record or not verify_password(payload.password, record["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        user = {k: v for k, v in record.items() if k != "password_hash"}
        token = create_access_token(
            user_id=user["user_id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            secret=settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
            expire_minutes=settings.jwt_expire_minutes,
        )
        return {"access_token": token, "token_type": "bearer", "user": user}

    @app.get("/api/v1/auth/me", tags=["Authentication"])
    async def me(user: Dict[str, Any] = Depends(get_current_user)):
        return {"user": user}

    # --- Courses & Knowledge Base ---
    @app.get("/api/v1/courses", tags=["Knowledge Base"])
    async def list_courses():
        return {"courses": db.list_courses()}

    @app.get("/api/v1/documents", tags=["Knowledge Base"])
    async def list_documents(course_code: Optional[str] = None):
        docs = db.list_documents(course_code=course_code)
        return {"count": len(docs), "documents": docs}

    @app.post("/api/v1/documents/upload", tags=["Knowledge Base"])
    async def upload_document(
        file: UploadFile = File(...),
        course_code: str = Form(default="CS101"),
        document_title: Optional[str] = Form(default=None),
        user: Dict[str, Any] = Depends(require_roles(["faculty", "admin"])),
    ):
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        try:
            passages = parse_uploaded_file(
                filename=file.filename or "upload.txt",
                content=content,
                document_title=document_title,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        if not passages:
            raise HTTPException(status_code=400, detail="No readable text extracted from file.")

        doc_id = passages[0].document_id
        title = passages[0].document_title
        max_page = max((p.page_number or 1) for p in passages)

        # Save raw file locally for auditability
        uploads_dir = settings.resolve_path(settings.uploads_dir)
        uploads_dir.mkdir(parents=True, exist_ok=True)
        safe_name = f"{doc_id}_{Path(file.filename or 'doc.txt').name}"
        (uploads_dir / safe_name).write_bytes(content)

        chunk_dicts = [p.model_dump() for p in passages]
        db.add_document_with_chunks(
            document_id=doc_id,
            document_title=title,
            course_code=course_code,
            filename=file.filename or safe_name,
            page_count=max_page,
            uploaded_by=user["user_id"],
            chunks=chunk_dicts,
        )
        # Immediately re-index FAISS + BM25
        retriever.rebuild_index(db.list_all_chunks())
        return {
            "document_id": doc_id,
            "document_title": title,
            "course_code": course_code,
            "page_count": max_page,
            "chunk_count": len(chunk_dicts),
            "faiss_total_chunks": len(retriever.chunks),
        }

    @app.delete("/api/v1/documents/{document_id}", tags=["Knowledge Base"])
    async def delete_document(
        document_id: str,
        user: Dict[str, Any] = Depends(require_roles(["faculty", "admin"])),
    ):
        if not db.delete_document(document_id):
            raise HTTPException(status_code=404, detail="Document not found.")
        retriever.rebuild_index(db.list_all_chunks())
        return {"deleted": document_id, "faiss_total_chunks": len(retriever.chunks)}

    # --- Core PS7 -> PS2 Unified Endpoint (Stage 2 Tech Doc p.9) ---
    @app.post("/api/v1/ask", tags=["PS7 + PS2 Grounded QA"])
    async def ask(
        payload: AskRequest,
        user: Dict[str, Any] = Depends(get_current_user),
    ):
        t0 = time.perf_counter()

        # 1. Hybrid FAISS + BM25 Retrieval
        t_ret = time.perf_counter()
        passages = retriever.search(
            query=payload.question,
            top_k=settings.top_k_retrieval,
            course_code=payload.course_code or None,
        )
        lat_ret = round((time.perf_counter() - t_ret) * 1000, 1)

        # 2. Grounded Local Answer Generation + Citations
        t_gen = time.perf_counter()
        answer, citations, generator_mode = await generate_grounded_answer(
            question=payload.question,
            passages=passages,
            llm_backend=settings.llm_backend,
            ollama_base_url=settings.ollama_base_url,
            ollama_model=settings.ollama_model,
            simulate_hallucination=payload.simulate_hallucination,
        )
        lat_gen = round((time.perf_counter() - t_gen) * 1000, 1)

        # 3. Mandatory PS2 Reliability Verification Hook (POST http://127.0.0.1:8001/verify)
        t_ver = time.perf_counter()
        verification = await verifier.verify(
            question=payload.question,
            generated_answer=answer,
            retrieved_passages=passages,
            citations=citations,
        )
        lat_ver = round((time.perf_counter() - t_ver) * 1000, 1)
        lat_total = round((time.perf_counter() - t0) * 1000, 1)

        conv_id = db.ensure_conversation(
            user_id=user["user_id"],
            question=payload.question,
            course_code=payload.course_code,
            conversation_id=payload.conversation_id,
        )
        msg_id = f"MSG-{uuid.uuid4().hex[:8].upper()}"
        record = {
            "message_id": msg_id,
            "conversation_id": conv_id,
            "user_id": user["user_id"],
            "question": payload.question,
            "answer": answer,
            "course_code": payload.course_code,
            "citations": citations,
            "retrieved_passages": passages,
            "verification": verification,
            "trust_verdict": verification.get("trust_verdict", "Verification unavailable"),
            "reliability_score": verification.get("reliability_score"),
            "hallucination_risk": verification.get("hallucination_risk"),
            "latency_total_ms": lat_total,
            "latency_retrieval_ms": lat_ret,
            "latency_generation_ms": lat_gen,
            "latency_verification_ms": lat_ver,
            "generator_mode": generator_mode,
        }
        db.save_message(record)

        return {
            **record,
            "within_latency_budget": lat_total <= 10000.0,
            "pipeline_timings_ms": {
                "retrieval_faiss_bm25": lat_ret,
                "generation": lat_gen,
                "ps2_verification": lat_ver,
                "total": lat_total,
            },
        }

    # --- Conversations ---
    @app.get("/api/v1/conversations", tags=["Student Chat History"])
    async def list_conversations(user: Dict[str, Any] = Depends(get_current_user)):
        include_all = user["role"] in {"faculty", "admin"}
        return {"conversations": db.list_conversations(user["user_id"], include_all=include_all)}

    @app.get("/api/v1/conversations/{conversation_id}", tags=["Student Chat History"])
    async def get_conversation(
        conversation_id: str,
        user: Dict[str, Any] = Depends(get_current_user),
    ):
        return {
            "conversation_id": conversation_id,
            "messages": db.get_conversation_messages(conversation_id),
        }

    # --- Faculty Citation Audit & Analytics ---
    @app.get("/api/v1/faculty/audits", tags=["Faculty Dashboard"])
    async def faculty_audits(
        limit: int = 50,
        user: Dict[str, Any] = Depends(require_roles(["faculty", "admin"])),
    ):
        return {"audits": db.list_audits(limit=limit), "analytics": db.get_platform_analytics()}

    @app.post("/api/v1/faculty/audits/{message_id}/review", tags=["Faculty Dashboard"])
    async def review_audit(
        message_id: str,
        payload: AuditReviewRequest,
        user: Dict[str, Any] = Depends(require_roles(["faculty", "admin"])),
    ):
        ok = db.update_audit_review(message_id, payload.faculty_status, payload.note, user["name"])
        if not ok:
            raise HTTPException(status_code=404, detail="Message audit record not found.")
        return {"updated": message_id, "faculty_status": payload.faculty_status, "reviewed_by": user["name"]}

    # --- Admin Dashboard ---
    @app.get("/api/v1/admin/overview", tags=["Admin Dashboard"])
    async def admin_overview(
        user: Dict[str, Any] = Depends(require_roles(["admin"])),
    ):
        ps2_health = await verifier.check_health()
        return {
            "analytics": db.get_platform_analytics(),
            "ps2_health": ps2_health,
            "ps7_index": {
                "faiss_chunks_indexed": len(retriever.chunks),
                "vector_backend": retriever.vector_backend,
                "embedding_model": settings.embedding_model_name,
                "llm_backend": settings.llm_backend,
                "offline_mode": settings.hf_local_only,
            },
            "users": db.list_users(),
            "documents": db.list_documents(),
        }

    @app.patch("/api/v1/admin/users/{user_id}/role", tags=["Admin Dashboard"])
    async def change_user_role(
        user_id: str,
        payload: RoleUpdateRequest,
        user: Dict[str, Any] = Depends(require_roles(["admin"])),
    ):
        if not db.update_user_role(user_id, payload.role):
            raise HTTPException(status_code=404, detail="User not found.")
        return {"user_id": user_id, "new_role": payload.role}

    return app


app = create_ps7_app()
