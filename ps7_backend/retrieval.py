"""PS7 Hybrid Retrieval Engine: FAISS Vector Search + BM25 Keyword Search (RRF Re-ranking).

Uses local cached sentence-transformers/all-MiniLM-L6-v2 embeddings (100% offline, CPU-safe).
Attempts native FAISS `IndexFlatIP` first; if the host platform lacks a compatible FAISS
native DLL (e.g. certain Windows Python 3.14 builds), falls back seamlessly to exact
L2-normalized NumPy inner-product search (`numpy_exact_ip`, mathematically identical to
`IndexFlatIP`) persisted to disk — and reports the active backend honestly in /api/v1/health.
"""

import logging
import re
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Optional

import numpy as np
from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

# Safe optional FAISS load (Linux/Docker Python 3.12 uses native FAISS automatically)
_FAISS_MODULE = None
_FAISS_ERROR: Optional[str] = None
try:
    import faiss as _faiss_mod  # type: ignore

    _FAISS_MODULE = _faiss_mod
except Exception as _exc:
    _FAISS_MODULE = None
    _FAISS_ERROR = str(_exc)
    logger.warning(
        "Native FAISS unavailable on this runtime (%s); using exact NumPy IndexFlatIP equivalent.",
        _exc,
    )


def _tokenize_bm25(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 1]


class HybridRetriever:
    """Combines dense vector search (FAISS / exact NumPy IP) with BM25 lexical search."""

    def __init__(
        self,
        embedding_model_name: str,
        faiss_index_path: Path,
        device: str = "cpu",
        local_only: bool = True,
    ) -> None:
        self.embedding_model_name = embedding_model_name
        self.faiss_index_path = faiss_index_path
        self.device = device
        self.local_only = local_only
        self._lock = Lock()

        self.embedder = None
        self.embed_error: Optional[str] = None
        self.index = None
        self.matrix: Optional[np.ndarray] = None
        self.bm25: Optional[BM25Okapi] = None
        self.chunks: List[Dict[str, Any]] = []
        self.dimension: int = 384
        self.vector_backend: str = "faiss" if _FAISS_MODULE is not None else "numpy_exact_ip"

    def load_embedder(self) -> None:
        if self.embedder is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer

            logger.info(
                "PS7 loading local embedding model '%s' (local_only=%s)...",
                self.embedding_model_name,
                self.local_only,
            )
            self.embedder = SentenceTransformer(
                self.embedding_model_name,
                device=self.device,
                local_files_only=self.local_only,
            )
            dim_fn = getattr(self.embedder, "get_embedding_dimension", None) or getattr(
                self.embedder, "get_sentence_embedding_dimension", None
            )
            self.dimension = (dim_fn() if dim_fn else 384) or 384
            self.embed_error = None
            logger.info("PS7 embedding model ready (dim=%d, backend=%s).", self.dimension, self.vector_backend)
        except Exception as exc:
            self.embedder = None
            self.embed_error = str(exc)
            logger.error("PS7 failed to load embedding model: %s", exc)

    def _encode(self, texts: List[str]) -> np.ndarray:
        if not self.embedder or not texts:
            return np.zeros((0, self.dimension), dtype=np.float32)
        embs = self.embedder.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(embs, dtype=np.float32)

    def rebuild_index(self, chunks: List[Dict[str, Any]]) -> None:
        """Build dense vector index (FAISS or exact NumPy IP) and BM25Okapi index."""
        with self._lock:
            self.chunks = list(chunks)
            if not self.chunks:
                self.index = None
                self.matrix = np.zeros((0, self.dimension), dtype=np.float32)
                self.bm25 = None
                return

            texts = [c["text"] for c in self.chunks]
            tokenized = [
                _tokenize_bm25(f"{c['document_title']} {c.get('section', '')} {c['text']}")
                for c in self.chunks
            ]
            self.bm25 = BM25Okapi(tokenized)

            if self.embedder is not None:
                vecs = self._encode(texts)
                self.matrix = vecs
                self.faiss_index_path.parent.mkdir(parents=True, exist_ok=True)
                if _FAISS_MODULE is not None:
                    idx = _FAISS_MODULE.IndexFlatIP(vecs.shape[1])
                    idx.add(vecs)
                    self.index = idx
                    _FAISS_MODULE.write_index(idx, str(self.faiss_index_path))
                    self.vector_backend = "faiss"
                else:
                    self.index = None
                    np.save(str(self.faiss_index_path.with_suffix(".npy")), vecs)
                    self.vector_backend = "numpy_exact_ip"
                logger.info(
                    "Rebuilt hybrid index: %d chunks indexed in %s + BM25.",
                    len(self.chunks),
                    self.vector_backend,
                )
            else:
                self.index = None
                self.matrix = None
                logger.warning("Rebuilt BM25-only index (embedding model unavailable).")

    def search(
        self,
        query: str,
        top_k: int = 4,
        course_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Hybrid dense vector + BM25 retrieval fused via Reciprocal Rank Fusion (RRF)."""
        with self._lock:
            if not self.chunks:
                return []

            n = len(self.chunks)
            allowed_indices = [
                i
                for i, c in enumerate(self.chunks)
                if not course_code or c.get("course_code") == course_code
            ]
            if not allowed_indices:
                return []

            # 1. Dense semantic ranking (FAISS IndexFlatIP or exact NumPy inner product)
            vec_ranks: Dict[int, int] = {}
            vec_scores: Dict[int, float] = {}
            if self.embedder is not None and (self.index is not None or self.matrix is not None):
                q_vec = self._encode([query])
                if self.index is not None:
                    scores, ids = self.index.search(q_vec, n)
                    ordered = [(int(i), float(s)) for s, i in zip(scores[0], ids[0]) if int(i) >= 0]
                else:
                    raw = np.matmul(self.matrix, q_vec[0])  # exact L2-normalized IP
                    idx_order = np.argsort(-raw)
                    ordered = [(int(i), float(raw[int(i)])) for i in idx_order]

                rank = 1
                for idx_int, score in ordered:
                    if course_code and self.chunks[idx_int].get("course_code") != course_code:
                        continue
                    vec_scores[idx_int] = max(0.0, score)
                    vec_ranks[idx_int] = rank
                    rank += 1

            # 2. BM25 keyword ranking
            bm25_ranks: Dict[int, int] = {}
            bm25_scores: Dict[int, float] = {}
            if self.bm25 is not None:
                q_tokens = _tokenize_bm25(query)
                if q_tokens:
                    raw_bm25 = self.bm25.get_scores(q_tokens)
                    order = sorted(allowed_indices, key=lambda i: -float(raw_bm25[i]))
                    for rank, idx_int in enumerate(order, start=1):
                        sc = float(raw_bm25[idx_int])
                        bm25_scores[idx_int] = sc
                        if sc > 0:
                            bm25_ranks[idx_int] = rank

            # 3. Reciprocal Rank Fusion (k=60)
            rrf_k = 60.0
            fused: List[tuple[int, float]] = []
            for idx_int in allowed_indices:
                score = 0.0
                if idx_int in vec_ranks:
                    score += 0.65 / (rrf_k + vec_ranks[idx_int])
                if idx_int in bm25_ranks:
                    score += 0.35 / (rrf_k + bm25_ranks[idx_int])
                fused.append((idx_int, score))

            fused.sort(key=lambda x: -x[1])
            results: List[Dict[str, Any]] = []
            for idx_int, rrf_score in fused[:top_k]:
                sim = vec_scores.get(idx_int, 0.0)
                bm = bm25_scores.get(idx_int, 0.0)
                if self.embedder is not None and sim < 0.20 and bm <= 0.0:
                    continue
                ch = dict(self.chunks[idx_int])
                ch["retrieval_score"] = round(rrf_score * 60.0, 4)
                ch["faiss_similarity"] = round(sim, 4)
                ch["bm25_score"] = round(bm, 4)
                ch["vector_backend"] = self.vector_backend
                results.append(ch)
            return results
