"""Configuration for TrueScholar PS7 Backend (Developer 1: Harshini Kishore)."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class PS7Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env.ps7",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TrueScholar PS7 — Local RAG & Academic Platform"
    app_version: str = "1.0.0"
    host: str = "0.0.0.0"
    port: int = 8000

    # Connection to Sneha's independent PS2 AI Reliability Verification Engine
    verifier_base_url: str = "http://127.0.0.1:8001"
    verifier_timeout_sec: float = 20.0

    # Auth (override JWT_SECRET_KEY in production env)
    jwt_secret_key: str = "truescholar-hackwithamypo-2026-pacers-dev-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # Storage paths
    database_path: str = "data/ps7_platform.db"
    faiss_index_path: str = "data/ps7_faiss.index"
    uploads_dir: str = "data/uploads"
    seed_references_path: str = "data/trusted_references.json"

    # Local embedding model for FAISS vector retrieval (reuses cached offline model)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    hf_local_only: bool = True
    device: str = "cpu"
    top_k_retrieval: int = 4

    # Optional local LLM via Ollama (Llama 3 8B Instruct / Mistral 7B per Stage 2 Tech Doc)
    # Default "extractive" runs 100% offline on CPU with zero GPU/Ollama requirement
    llm_backend: str = "extractive"  # "extractive" | "ollama"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3:8b-instruct"

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    )

    def resolve_path(self, rel_or_abs: str) -> Path:
        p = Path(rel_or_abs)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_ps7_settings() -> PS7Settings:
    return PS7Settings()
