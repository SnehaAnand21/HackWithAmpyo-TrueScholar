"""Module 6: Contradiction Detection Engine.

Performs both:
1. Claim-to-source contradiction detection (DeBERTa NLI + deterministic numeric/year/
   percentage/complexity/negation polarity conflict checks).
2. Cross-source contradiction detection (identifies conflicting statements among
   retrieved academic passages themselves).

Never rewrites or replaces the original generated answer; surfaces traceable evidence
and severity ratings instead.
"""

import re
from typing import Dict, List, Set, Tuple

import numpy as np

from app.config import Settings
from app.core.nli_engine import NLIEngine
from app.schemas.common import (
    ContradictionRecord,
    ContradictionSeverity,
    EvidencePassageInput,
    ExtractedClaim,
    MatchedEvidence,
)

_YEAR_PATTERN = re.compile(r"\b(1[5-9]\d{2}|20[0-3]\d)\b")
_PERCENT_PATTERN = re.compile(r"\b(\d+(?:\.\d+)?)\s*%")
_COMPLEXITY_PATTERN = re.compile(r"\bO\([^)]+\)")
_NEGATION_WORDS = {
    "not", "no", "never", "none", "neither", "nor", "cannot", "can't",
    "won't", "wouldn't", "doesn't", "don't", "didn't", "isn't", "aren't",
    "wasn't", "weren't", "impossible", "false", "incorrect", "fails",
    "unable", "without", "forbid", "prohibited", "mandatory",
}
_ANTONYM_PAIRS = [
    ({"always", "every", "all", "mandatory", "required"}, {"never", "none", "optional", "prohibited", "forbidden"}),
    ({"increase", "increases", "increased", "higher", "faster", "larger", "greater"}, {"decrease", "decreases", "decreased", "lower", "slower", "smaller", "less"}),
    ({"true", "valid", "supported", "correct", "allows", "enables"}, {"false", "invalid", "unsupported", "incorrect", "disallows", "prevents"}),
    ({"synchronous", "blocking", "mutable", "compiled", "supervised", "lossless"}, {"asynchronous", "non-blocking", "immutable", "interpreted", "unsupervised", "lossy"}),
    ({"fifo", "queue"}, {"lifo", "stack"}),
    ({"tcp"}, {"udp"}),
    ({"acid"}, {"base"}),
]

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "in", "on", "of", "to", "for",
    "with", "and", "or", "by", "from", "as", "it", "this", "that", "its", "be",
}


def _content_tokens(text: str) -> Set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) > 2 and t not in _STOPWORDS}


def detect_numeric_and_fact_conflicts(claim_text: str, evidence_text: str) -> List[str]:
    """Identify concrete year, percentage, or algorithmic complexity mismatches."""
    conflicts: List[str] = []

    # Years (only flag when both mention a year and share strong topical overlap)
    c_years = set(_YEAR_PATTERN.findall(claim_text))
    e_years = set(_YEAR_PATTERN.findall(evidence_text))
    if c_years and e_years and not (c_years & e_years):
        # Verify they are talking about the same topic (at least 2 overlapping content words)
        if len(_content_tokens(claim_text) & _content_tokens(evidence_text)) >= 2:
            conflicts.append(
                f"Year mismatch: claim cites {sorted(c_years)}, source states {sorted(e_years)}"
            )

    # Percentages
    c_pct = set(_PERCENT_PATTERN.findall(claim_text))
    e_pct = set(_PERCENT_PATTERN.findall(evidence_text))
    if c_pct and e_pct and not (c_pct & e_pct):
        if len(_content_tokens(claim_text) & _content_tokens(evidence_text)) >= 2:
            conflicts.append(
                f"Percentage mismatch: claim cites {sorted(c_pct)}%, source states {sorted(e_pct)}%"
            )

    # Big-O complexity
    c_comp = {c.replace(" ", "").lower() for c in _COMPLEXITY_PATTERN.findall(claim_text)}
    e_comp = {c.replace(" ", "").lower() for c in _COMPLEXITY_PATTERN.findall(evidence_text)}
    if c_comp and e_comp and not (c_comp & e_comp):
        if len(_content_tokens(claim_text) & _content_tokens(evidence_text)) >= 2:
            conflicts.append(
                f"Complexity mismatch: claim states {sorted(c_comp)}, source states {sorted(e_comp)}"
            )

    return conflicts


def detect_negation_or_antonym_conflict(claim_text: str, evidence_text: str) -> Tuple[bool, List[str]]:
    """Detect negation flips or antonym conflicts when texts share high topical overlap."""
    c_words = set(re.findall(r"[a-z']+", claim_text.lower()))
    e_words = set(re.findall(r"[a-z']+", evidence_text.lower()))
    shared = (c_words & e_words) - _STOPWORDS - _NEGATION_WORDS
    signals: List[str] = []

    if len(shared) < 2:
        return False, signals

    c_neg = bool(c_words & _NEGATION_WORDS)
    e_neg = bool(e_words & _NEGATION_WORDS)
    if c_neg != e_neg:
        signals.append("Negation polarity differs between claim and source excerpt")

    for group_a, group_b in _ANTONYM_PAIRS:
        if (c_words & group_a and e_words & group_b) or (c_words & group_b and e_words & group_a):
            signals.append(
                f"Opposing terms detected ({sorted((c_words & (group_a | group_b)))} vs {sorted((e_words & (group_a | group_b)))})"
            )

    return bool(signals), signals


def _severity_from_score(score: float, has_numeric: bool) -> ContradictionSeverity:
    if score >= 0.88 or (has_numeric and score >= 0.70):
        return ContradictionSeverity.CRITICAL
    if score >= 0.75 or has_numeric:
        return ContradictionSeverity.HIGH
    if score >= 0.58:
        return ContradictionSeverity.MODERATE
    return ContradictionSeverity.LOW


class ContradictionDetector:
    """Detects both claim-to-source and cross-source contradictions."""

    def __init__(self, nli_engine: NLIEngine, settings: Settings) -> None:
        self.nli_engine = nli_engine
        self.settings = settings

    def detect_claim_to_source(
        self,
        claims: List[ExtractedClaim],
        matched_map: Dict[str, List[MatchedEvidence]],
    ) -> List[ContradictionRecord]:
        records: List[ContradictionRecord] = []
        counter = 1

        for claim in claims:
            if not claim.is_verifiable:
                continue
            ev_list = matched_map.get(claim.claim_id, [])
            for ev in ev_list:
                if not ev.is_relevant:
                    continue

                numeric_conflicts = detect_numeric_and_fact_conflicts(claim.text, ev.excerpt)
                # Also check against full passage text if excerpt was shortened
                if not numeric_conflicts and len(ev.text) > len(ev.excerpt):
                    numeric_conflicts = detect_numeric_and_fact_conflicts(claim.text, ev.text)

                neg_conflict, neg_signals = detect_negation_or_antonym_conflict(
                    claim.text, ev.excerpt
                )

                ev.numeric_conflicts = numeric_conflicts
                ev.negation_conflict = neg_conflict

                nli_con = ev.nli.contradiction if ev.nli else 0.0
                nli_ent = ev.nli.entailment if ev.nli else 0.0

                signals: List[str] = []
                is_contra = False

                if nli_con >= self.settings.nli_contradiction_threshold and nli_con > nli_ent:
                    is_contra = True
                    signals.append(f"DeBERTa NLI contradiction={nli_con:.2f}")
                if numeric_conflicts and ev.semantic_similarity >= 0.30 and nli_ent < 0.75:
                    is_contra = True
                    signals.extend(numeric_conflicts)
                if (
                    neg_conflict
                    and ev.semantic_similarity >= 0.45
                    and nli_con >= 0.35
                    and nli_con > nli_ent
                ):
                    is_contra = True
                    signals.extend(neg_signals)

                if not is_contra:
                    continue

                # Combined contradiction score for severity ranking
                contra_score = nli_con
                if numeric_conflicts:
                    contra_score = max(contra_score, 0.80)
                if neg_conflict and nli_con >= 0.40:
                    contra_score = max(contra_score, min(0.95, nli_con + 0.10))
                contra_score = round(min(1.0, contra_score), 4)

                severity = _severity_from_score(contra_score, bool(numeric_conflicts))

                if numeric_conflicts:
                    explanation = (
                        f"Direct conflict with '{ev.document_title}'"
                        f"{f' (p. {ev.page_number})' if ev.page_number is not None else ''}: "
                        f"{'; '.join(numeric_conflicts)}."
                    )
                elif neg_conflict:
                    explanation = (
                        f"Contradiction detected against '{ev.document_title}'"
                        f"{f' (p. {ev.page_number})' if ev.page_number is not None else ''}: "
                        f"the claim polarity/meaning conflicts with the retrieved excerpt "
                        f"(NLI contradiction probability {nli_con:.0%})."
                    )
                else:
                    explanation = (
                        f"The claim is contradicted by '{ev.document_title}'"
                        f"{f' (p. {ev.page_number})' if ev.page_number is not None else ''} "
                        f"(DeBERTa NLI contradiction probability {nli_con:.0%} vs entailment {nli_ent:.0%})."
                    )

                records.append(
                    ContradictionRecord(
                        contradiction_id=f"CTR-{counter:03d}",
                        contradiction_type="claim_to_source",
                        claim_id=claim.claim_id,
                        evidence_id=ev.passage_id,
                        document_id=ev.document_id,
                        document_title=ev.document_title,
                        page_number=ev.page_number,
                        claim_text=claim.text,
                        evidence_excerpt=ev.excerpt,
                        contradiction_score=contra_score,
                        severity=severity,
                        detected_signals=signals,
                        explanation=explanation,
                    )
                )
                counter += 1

        # Deduplicate per (claim_id, evidence_id) keeping highest score
        dedup: Dict[Tuple[str, str], ContradictionRecord] = {}
        for rec in records:
            key = (rec.claim_id or "", rec.evidence_id)
            if key not in dedup or rec.contradiction_score > dedup[key].contradiction_score:
                dedup[key] = rec
        return sorted(dedup.values(), key=lambda r: -r.contradiction_score)

    def detect_cross_source(
        self,
        passages: List[EvidencePassageInput],
        passage_embs: np.ndarray,
    ) -> List[ContradictionRecord]:
        """Identify conflicting statements across different retrieved source passages."""
        if len(passages) < 2 or passage_embs.shape[0] < 2:
            return []

        # Compare only semantically similar passages (different passage_ids) to stay fast (<10s)
        norms = np.maximum(np.linalg.norm(passage_embs, axis=1, keepdims=True), 1e-12)
        normed = passage_embs / norms
        sim_matrix = np.matmul(normed, normed.T)

        candidate_pairs: List[Tuple[int, int, float]] = []
        for i in range(len(passages)):
            for j in range(i + 1, len(passages)):
                if passages[i].passage_id == passages[j].passage_id:
                    continue
                sim = float(sim_matrix[i, j])
                if sim >= 0.50:
                    candidate_pairs.append((i, j, sim))

        # Cap comparisons to top 10 most similar passage pairs to guarantee CPU latency budget
        candidate_pairs.sort(key=lambda x: -x[2])
        candidate_pairs = candidate_pairs[:10]
        if not candidate_pairs:
            return []

        nli_inputs = [
            (passages[i].text[:480], passages[j].text[:480]) for i, j, _ in candidate_pairs
        ]
        # Bidirectional check ensures symmetric conflict detection
        reverse_inputs = [
            (passages[j].text[:480], passages[i].text[:480]) for i, j, _ in candidate_pairs
        ]
        fwd_probs = self.nli_engine.predict_pairs(nli_inputs)
        rev_probs = self.nli_engine.predict_pairs(reverse_inputs)

        records: List[ContradictionRecord] = []
        counter = 1
        for (i, j, sim), fwd, rev in zip(candidate_pairs, fwd_probs, rev_probs):
            p_a, p_b = passages[i], passages[j]
            numeric_conflicts = detect_numeric_and_fact_conflicts(p_a.text, p_b.text)
            neg_conflict, neg_signals = detect_negation_or_antonym_conflict(p_a.text, p_b.text)

            max_con = max(fwd.contradiction, rev.contradiction)
            max_ent = max(fwd.entailment, rev.entailment)
            is_cross_conflict = (
                (max_con >= self.settings.cross_source_contradiction_threshold and max_con > max_ent)
                or (bool(numeric_conflicts) and sim >= 0.55 and max_ent < 0.70)
            )
            if not is_cross_conflict:
                continue

            signals = [f"Semantic similarity={sim:.2f}", f"Max NLI contradiction={max_con:.2f}"]
            if numeric_conflicts:
                signals.extend(numeric_conflicts)
            if neg_conflict:
                signals.extend(neg_signals)

            score = round(min(1.0, max(max_con, 0.80 if numeric_conflicts else 0.0)), 4)
            records.append(
                ContradictionRecord(
                    contradiction_id=f"XCTR-{counter:03d}",
                    contradiction_type="cross_source",
                    claim_id=None,
                    evidence_id=p_a.passage_id,
                    conflicting_evidence_id=p_b.passage_id,
                    document_id=p_a.document_id,
                    document_title=p_a.document_title,
                    page_number=p_a.page_number,
                    evidence_excerpt=p_a.text[:280],
                    conflicting_excerpt=p_b.text[:280],
                    contradiction_score=score,
                    severity=_severity_from_score(score, bool(numeric_conflicts)),
                    detected_signals=signals,
                    explanation=(
                        f"Cross-source conflict between '{p_a.document_title}'"
                        f"{f' (p. {p_a.page_number})' if p_a.page_number is not None else ''} and "
                        f"'{p_b.document_title}'"
                        f"{f' (p. {p_b.page_number})' if p_b.page_number is not None else ''}: "
                        f"{'; '.join(numeric_conflicts) if numeric_conflicts else f'NLI contradiction probability {max_con:.0%}.'}"
                    ),
                )
            )
            counter += 1

        return records

    @staticmethod
    def build_summary(
        claim_contradictions: List[ContradictionRecord],
        cross_source_contradictions: List[ContradictionRecord],
    ) -> str:
        c_cnt = len(claim_contradictions)
        x_cnt = len(cross_source_contradictions)
        if c_cnt == 0 and x_cnt == 0:
            return "No direct claim-to-source or cross-source contradictions were detected."
        parts = []
        if c_cnt > 0:
            max_sev = max(
                claim_contradictions,
                key=lambda r: {"low": 1, "moderate": 2, "high": 3, "critical": 4}[r.severity.value],
            ).severity.value
            parts.append(
                f"{c_cnt} claim-to-source contradiction(s) detected (highest severity: {max_sev})"
            )
        if x_cnt > 0:
            parts.append(
                f"{x_cnt} cross-source contradiction(s) found among retrieved passages"
            )
        return "; ".join(parts) + "."
