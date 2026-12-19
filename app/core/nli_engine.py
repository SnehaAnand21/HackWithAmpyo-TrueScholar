"""Module 4: Natural Language Inference (NLI) Engine.

Uses a locally hosted DeBERTa-v3 NLI model to evaluate logical relationships between
retrieved source evidence (premise) and each extracted claim (hypothesis):
- Entailment
- Contradiction
- Neutral

Key methodological guarantees:
- Semantic similarity (Module 3) is NEVER conflated with logical entailment.
- Neutral classification is NOT treated as definite proof of fabrication.
- Full probability distributions are preserved and reported for explainability.
"""

from typing import Dict, List, Optional, Tuple

import numpy as np

from app.config import Settings
from app.core.model_manager import ModelManager
from app.schemas.common import MatchedEvidence, NLIProbabilities


class NLIEngine:
    """Runs batched local DeBERTa NLI inference on (premise, hypothesis) pairs."""

    def __init__(self, model_manager: ModelManager, settings: Settings) -> None:
        self.model_manager = model_manager
        self.settings = settings

    def predict_pairs(self, pairs: List[Tuple[str, str]]) -> List[NLIProbabilities]:
        """Run NLI inference on a list of (premise, hypothesis) tuples."""
        if not pairs:
            return []
        if not self.model_manager.nli_model or not self.model_manager.nli_tokenizer:
            raise RuntimeError("Local DeBERTa NLI model is not loaded.")

        import torch

        tokenizer = self.model_manager.nli_tokenizer
        model = self.model_manager.nli_model
        label_map = self.model_manager.nli_label_map
        device = self.settings.device
        batch_size = self.settings.nli_batch_size

        idx_ent = label_map["entailment"]
        idx_neu = label_map["neutral"]
        idx_con = label_map["contradiction"]

        outputs: List[NLIProbabilities] = []

        for start in range(0, len(pairs), batch_size):
            batch = pairs[start : start + batch_size]
            premises = [p for p, _ in batch]
            hypotheses = [h for _, h in batch]

            encoded = tokenizer(
                premises,
                hypotheses,
                padding=True,
                truncation=True,
                max_length=self.settings.nli_max_length,
                return_tensors="pt",
            )
            encoded = {k: v.to(device) for k, v in encoded.items()}

            with torch.no_grad():
                logits = model(**encoded).logits
                probs = torch.softmax(logits, dim=-1).cpu().numpy()

            for row in probs:
                p_ent = float(np.clip(row[idx_ent], 0.0, 1.0))
                p_neu = float(np.clip(row[idx_neu], 0.0, 1.0))
                p_con = float(np.clip(row[idx_con], 0.0, 1.0))
                scores = {
                    "entailment": p_ent,
                    "neutral": p_neu,
                    "contradiction": p_con,
                }
                pred_label = max(scores, key=scores.get)
                outputs.append(
                    NLIProbabilities(
                        entailment=round(p_ent, 4),
                        neutral=round(p_neu, 4),
                        contradiction=round(p_con, 4),
                        predicted_label=pred_label,
                        confidence=round(scores[pred_label], 4),
                    )
                )

        return outputs

    def evaluate_matched_evidence(
        self,
        claim_texts: Dict[str, str],
        matched_map: Dict[str, List[MatchedEvidence]],
    ) -> Dict[str, List[MatchedEvidence]]:
        """Populate NLI probability distributions on all relevant matched passages."""
        pairs: List[Tuple[str, str]] = []
        refs: List[Tuple[str, int]] = []

        for claim_id, ev_list in matched_map.items():
            hypothesis = claim_texts.get(claim_id, "")
            if not hypothesis:
                continue
            for idx, ev in enumerate(ev_list):
                if ev.is_relevant:
                    premise = ev.excerpt.strip() or ev.text.strip()
                    pairs.append((premise, hypothesis))
                    refs.append((claim_id, idx))

        if not pairs:
            return matched_map

        nli_results = self.predict_pairs(pairs)
        for (claim_id, idx), nli_prob in zip(refs, nli_results):
            matched_map[claim_id][idx].nli = nli_prob

        return matched_map

    def aggregate_evidence_nli(
        self, ev_list: List[MatchedEvidence]
    ) -> Tuple[Optional[MatchedEvidence], Optional[MatchedEvidence], Optional[NLIProbabilities]]:
        """Aggregate multiple evidence NLI scores for a single claim.

        Returns:
            (best_supporting_evidence, strongest_contradicting_evidence, aggregated_nli)
        """
        evaluated = [e for e in ev_list if e.is_relevant and e.nli is not None]
        if not evaluated:
            return None, None, None

        # Best supporting candidate by entailment probability weighted by relevance
        best_support = max(
            evaluated,
            key=lambda e: (e.nli.entailment, e.semantic_similarity),
        )
        # Strongest contradicting candidate weighted by topical relevance & deterministic conflicts
        # so an unrelated low-similarity passage never overrides the actual conflicting source
        strongest_contra = max(
            evaluated,
            key=lambda e: (
                1 if e.numeric_conflicts else 0,
                e.nli.contradiction * max(0.25, e.semantic_similarity),
                e.semantic_similarity,
            ),
        )

        # Conservative weighted aggregation across relevant passages
        weights = np.array(
            [max(0.1, e.semantic_similarity) for e in evaluated], dtype=np.float32
        )
        weights = weights / weights.sum()
        ent_vals = np.array([e.nli.entailment for e in evaluated], dtype=np.float32)
        neu_vals = np.array([e.nli.neutral for e in evaluated], dtype=np.float32)
        con_vals = np.array([e.nli.contradiction for e in evaluated], dtype=np.float32)

        # Preserve strong contradiction signal if any highly relevant passage contradicts
        max_con = float(strongest_contra.nli.contradiction)
        max_ent = float(best_support.nli.entailment)
        avg_ent = float(np.dot(weights, ent_vals))
        avg_neu = float(np.dot(weights, neu_vals))
        avg_con = float(np.dot(weights, con_vals))

        agg_ent = 0.65 * max_ent + 0.35 * avg_ent
        agg_con = 0.70 * max_con + 0.30 * avg_con
        agg_neu = max(0.0, 1.0 - min(1.0, agg_ent + agg_con)) if (agg_ent + agg_con) > 1.0 else avg_neu

        total = max(agg_ent + agg_neu + agg_con, 1e-9)
        agg_ent /= total
        agg_neu /= total
        agg_con /= total

        scores = {
            "entailment": agg_ent,
            "neutral": agg_neu,
            "contradiction": agg_con,
        }
        pred = max(scores, key=scores.get)
        agg_nli = NLIProbabilities(
            entailment=round(float(agg_ent), 4),
            neutral=round(float(agg_neu), 4),
            contradiction=round(float(agg_con), 4),
            predicted_label=pred,
            confidence=round(float(scores[pred]), 4),
        )
        return best_support, strongest_contra, agg_nli
