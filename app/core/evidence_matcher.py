"""Module 3: Source Evidence Matching Engine.

Uses local Sentence-Transformers MiniLM embeddings to rank candidate source passages
against every extracted claim, preserving document IDs, titles, and page references.

IMPORTANT: Semantic similarity identifies *potentially relevant* evidence only.
It is NEVER treated as proof that a claim is true. Logical entailment is evaluated
separately by the local DeBERTa NLI model (Module 4).
"""

import re
from typing import List, Tuple

import numpy as np

from app.config import Settings
from app.core.claim_extractor import split_sentences_with_offsets
from app.core.model_manager import ModelManager
from app.schemas.common import EvidencePassageInput, ExtractedClaim, MatchedEvidence

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "and",
    "or", "but", "if", "then", "that", "this", "these", "those", "it", "its",
    "has", "have", "had", "do", "does", "did", "can", "could", "will", "would",
}


def _tokenize_content(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {t for t in tokens if len(t) > 1 and t not in _STOPWORDS}


def compute_lexical_overlap(claim_text: str, passage_text: str) -> float:
    """Compute content-word recall of claim tokens inside the passage."""
    c_tokens = _tokenize_content(claim_text)
    if not c_tokens:
        return 0.0
    p_tokens = _tokenize_content(passage_text)
    return round(len(c_tokens & p_tokens) / len(c_tokens), 4)


def _cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a_norm = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
    b_norm = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
    return np.matmul(a_norm, b_norm.T)


class EvidenceMatcher:
    """Embeds claims and passages with local MiniLM and ranks relevant evidence."""

    def __init__(self, model_manager: ModelManager, settings: Settings) -> None:
        self.model_manager = model_manager
        self.settings = settings

    def encode_texts(self, texts: List[str]) -> np.ndarray:
        if not self.model_manager.embedding_model:
            raise RuntimeError("Local embedding model is not loaded.")
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)
        emb = self.model_manager.embedding_model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(emb, dtype=np.float32)

    def _select_best_excerpt(
        self,
        claim_emb: np.ndarray,
        claim_text: str,
        passage_text: str,
    ) -> Tuple[str, float]:
        """Select the most semantically relevant 1-2 sentence excerpt from a passage."""
        sent_spans = split_sentences_with_offsets(passage_text)
        sentences = [s[0].strip() for s in sent_spans if len(s[0].strip()) >= 12]
        if len(sentences) <= 1:
            return passage_text.strip()[:360], 0.0

        sent_embs = self.encode_texts(sentences)
        sims = _cosine_matrix(claim_emb.reshape(1, -1), sent_embs)[0]
        best_idx = int(np.argmax(sims))
        best_sim = float(sims[best_idx])

        # Only narrow when a single sentence is a clearly better focal premise
        if len(passage_text) <= 260 and best_sim < 0.72:
            return passage_text.strip(), best_sim

        excerpt = sentences[best_idx]
        if len(excerpt) < 90 and best_idx + 1 < len(sentences):
            excerpt = f"{excerpt} {sentences[best_idx + 1]}"
        return excerpt.strip(), best_sim

    def match_claims_to_passages(
        self,
        claims: List[ExtractedClaim],
        passages: List[EvidencePassageInput],
    ) -> Tuple[dict[str, List[MatchedEvidence]], np.ndarray]:
        """Rank top-k candidate evidence passages for each verifiable claim.

        Returns:
            (mapping claim_id -> ranked MatchedEvidence list, passage_embeddings matrix)
        """
        verifiable = [c for c in claims if c.is_verifiable]
        if not verifiable or not passages:
            return {c.claim_id: [] for c in claims}, np.zeros((0, 384), dtype=np.float32)

        claim_texts = [c.text for c in verifiable]
        passage_texts = [p.text for p in passages]

        claim_embs = self.encode_texts(claim_texts)
        passage_embs = self.encode_texts(passage_texts)
        sim_matrix = _cosine_matrix(claim_embs, passage_embs)

        results: dict[str, List[MatchedEvidence]] = {c.claim_id: [] for c in claims}
        top_k = min(self.settings.evidence_top_k, len(passages))

        for c_idx, claim in enumerate(verifiable):
            raw_sims = sim_matrix[c_idx]
            # Hybrid ranking signal ONLY for candidate retrieval (never proof of truth)
            lex_scores = np.array(
                [compute_lexical_overlap(claim.text, p.text) for p in passages],
                dtype=np.float32,
            )
            combined_rank_scores = 0.78 * np.clip(raw_sims, 0.0, 1.0) + 0.22 * lex_scores
            top_indices = np.argsort(-combined_rank_scores)[:top_k]

            matched_list: List[MatchedEvidence] = []
            for rank_pos, p_idx in enumerate(top_indices, start=1):
                p = passages[int(p_idx)]
                sim_val = float(np.clip(raw_sims[int(p_idx)], 0.0, 1.0))
                lex_val = float(lex_scores[int(p_idx)])
                excerpt, sent_sim = self._select_best_excerpt(
                    claim_embs[c_idx], claim.text, p.text
                )
                effective_sim = max(sim_val, sent_sim)
                is_relevant = (
                    effective_sim >= self.settings.evidence_min_similarity
                    or (lex_val >= 0.45 and effective_sim >= 0.16)
                )
                matched_list.append(
                    MatchedEvidence(
                        passage_id=p.passage_id,
                        document_id=p.document_id,
                        document_title=p.document_title,
                        page_number=p.page_number,
                        text=p.text,
                        excerpt=excerpt,
                        semantic_similarity=round(effective_sim, 4),
                        lexical_overlap=round(lex_val, 4),
                        rank=rank_pos,
                        is_relevant=is_relevant,
                    )
                )

            results[claim.claim_id] = matched_list

        return results, passage_embs
