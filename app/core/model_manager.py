"""Local open-weight model manager (CPU-safe, offline-ready, honest availability reporting).

NO paid third-party APIs are used anywhere in this service.
Default models (sized for <= 8 GB RAM and < 10s CPU latency):
- Semantic Similarity: sentence-transformers/all-MiniLM-L6-v2
- Natural Language Inference: cross-encoder/nli-deberta-v3-small
"""

import logging
import os
import time
from threading import Lock
from typing import Dict, List, Optional, Tuple

import psutil

from app.config import Settings
from app.schemas.common import ModelStatus

logger = logging.getLogger(__name__)


def _resolve_nli_label_map(id2label: Dict[int, str]) -> Dict[str, int]:
    """Map model-specific label names dynamically to canonical entailment/neutral/contradiction."""
    canonical: Dict[str, int] = {}
    for raw_idx, raw_label in id2label.items():
        idx = int(raw_idx)
        label = str(raw_label).strip().lower()
        if "entail" in label:
            canonical["entailment"] = idx
        elif "contra" in label:
            canonical["contradiction"] = idx
        elif "neutral" in label:
            canonical["neutral"] = idx

    # Safe fallback only if model uses exact standard MNLI ordering without descriptive names
    if set(canonical.keys()) != {"entailment", "neutral", "contradiction"}:
        raise ValueError(
            f"Unsupported NLI label mapping from model config id2label={id2label}. "
            "Expected labels containing entailment, neutral, and contradiction."
        )
    return canonical


class ModelManager:
    """Loads, caches, and monitors local open-weight embedding and NLI models."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = Lock()

        self.embedding_model = None
        self.embedding_load_time_ms: Optional[float] = None
        self.embedding_error: Optional[str] = None

        self.nli_tokenizer = None
        self.nli_model = None
        self.nli_label_map: Dict[str, int] = {}
        self.nli_load_time_ms: Optional[float] = None
        self.nli_error: Optional[str] = None

    def load_all(self) -> None:
        """Attempt to load both local models; records errors cleanly without crashing."""
        if self.settings.hf_local_only:
            os.environ["HF_HUB_OFFLINE"] = "1"
            os.environ["TRANSFORMERS_OFFLINE"] = "1"

        with self._lock:
            self._load_embedding_model()
            self._load_nli_model()

    def _load_embedding_model(self) -> None:
        if self.embedding_model is not None:
            return
        start = time.perf_counter()
        try:
            from sentence_transformers import SentenceTransformer

            logger.info(
                "Loading local embedding model '%s' on device='%s' (local_only=%s)...",
                self.settings.embedding_model_name,
                self.settings.device,
                self.settings.hf_local_only,
            )
            self.embedding_model = SentenceTransformer(
                self.settings.embedding_model_name,
                device=self.settings.device,
                local_files_only=self.settings.hf_local_only,
            )
            self.embedding_load_time_ms = round((time.perf_counter() - start) * 1000, 1)
            self.embedding_error = None
            logger.info(
                "Loaded embedding model in %.1f ms.", self.embedding_load_time_ms
            )
        except Exception as exc:
            self.embedding_model = None
            self.embedding_error = str(exc)
            logger.error("Failed to load embedding model: %s", exc)

    def _load_nli_model(self) -> None:
        if self.nli_model is not None and self.nli_tokenizer is not None:
            return
        start = time.perf_counter()
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            logger.info(
                "Loading local NLI model '%s' on device='%s' (local_only=%s)...",
                self.settings.nli_model_name,
                self.settings.device,
                self.settings.hf_local_only,
            )
            tokenizer = AutoTokenizer.from_pretrained(
                self.settings.nli_model_name,
                local_files_only=self.settings.hf_local_only,
            )
            model = AutoModelForSequenceClassification.from_pretrained(
                self.settings.nli_model_name,
                local_files_only=self.settings.hf_local_only,
            )
            model.to(self.settings.device)
            model.eval()
            # Slightly limit CPU thread oversubscription on laptops
            if self.settings.device == "cpu":
                torch.set_num_threads(min(4, max(1, os.cpu_count() or 1)))

            label_map = _resolve_nli_label_map(model.config.id2label)

            self.nli_tokenizer = tokenizer
            self.nli_model = model
            self.nli_label_map = label_map
            self.nli_load_time_ms = round((time.perf_counter() - start) * 1000, 1)
            self.nli_error = None
            logger.info(
                "Loaded NLI model in %.1f ms (id2label=%s, map=%s).",
                self.nli_load_time_ms,
                model.config.id2label,
                label_map,
            )
        except Exception as exc:
            self.nli_tokenizer = None
            self.nli_model = None
            self.nli_error = str(exc)
            logger.error("Failed to load NLI model: %s", exc)

    @property
    def is_ready(self) -> bool:
        return (
            self.embedding_model is not None
            and self.nli_model is not None
            and self.nli_tokenizer is not None
        )

    def get_model_statuses(self) -> List[ModelStatus]:
        return [
            ModelStatus(
                name=self.settings.embedding_model_name,
                role="semantic_similarity_embeddings",
                loaded=self.embedding_model is not None,
                device=self.settings.device,
                offline_ready=self.embedding_model is not None,
                load_time_ms=self.embedding_load_time_ms,
                error=self.embedding_error,
            ),
            ModelStatus(
                name=self.settings.nli_model_name,
                role="natural_language_inference_deberta",
                loaded=self.nli_model is not None,
                device=self.settings.device,
                offline_ready=self.nli_model is not None,
                load_time_ms=self.nli_load_time_ms,
                error=self.nli_error,
            ),
        ]

    def get_memory_info(self) -> Tuple[float, float, float]:
        """Return (process_rss_mb, system_total_gb, system_available_gb)."""
        proc = psutil.Process(os.getpid())
        rss_mb = round(proc.memory_info().rss / (1024 * 1024), 1)
        vm = psutil.virtual_memory()
        total_gb = round(vm.total / (1024**3), 2)
        avail_gb = round(vm.available / (1024**3), 2)
        return rss_mb, total_gb, avail_gb
