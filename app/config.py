"""Central configuration management for the TrueScholar Verification Engine."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Service metadata
    app_name: str = "TrueScholar AI Reliability Verification Engine"
    app_version: str = "1.0.0"
    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8001

    # Local open-weight model identifiers (NO paid third-party APIs)
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    nli_model_name: str = "cross-encoder/nli-deberta-v3-small"
    device: str = "cpu"
    hf_local_only: bool = False
    preload_models_on_startup: bool = True

    # Evidence matching parameters
    evidence_top_k: int = Field(default=3, ge=1, le=20)
    evidence_min_similarity: float = Field(default=0.22, ge=0.0, le=1.0)
    high_similarity_threshold: float = Field(default=0.58, ge=0.0, le=1.0)

    # NLI inference parameters
    nli_entailment_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    nli_contradiction_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    nli_strong_contradiction_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    cross_source_contradiction_threshold: float = Field(default=0.72, ge=0.0, le=1.0)
    nli_max_length: int = Field(default=512, ge=128, le=1024)
    nli_batch_size: int = Field(default=16, ge=1, le=64)

    # Scoring parameters (documented transparent heuristic weights)
    score_weight_support: float = 0.55
    score_weight_contradiction_penalty: float = 0.35
    score_weight_coverage: float = 0.15
    score_weight_evidence_strength: float = 0.15
    score_weight_uncertainty_penalty: float = 0.15

    # Storage paths
    database_path: str = "data/truescholar_verify.db"
    trusted_references_path: str = "data/trusted_references.json"
    evaluation_dataset_path: str = "data/evaluation_dataset.json"
    demo_scenarios_path: str = "data/demo_scenarios.json"
    reports_dir: str = "reports"

    # API & runtime
    cors_origins: str = (
        "http://localhost:5173,http://localhost:3000,http://localhost:8000,"
        "http://127.0.0.1:5173,http://127.0.0.1:3000"
    )
    latency_budget_ms: float = 10000.0
    log_level: str = "INFO"

    def resolve_path(self, rel_or_abs: str) -> Path:
        p = Path(rel_or_abs)
        return p if p.is_absolute() else BASE_DIR / p

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
