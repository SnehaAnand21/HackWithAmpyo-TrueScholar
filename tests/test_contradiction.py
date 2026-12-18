"""Unit tests for deterministic contradiction detection and citation auditing."""

from app.core.claim_extractor import ClaimExtractor
from app.core.contradiction_detector import (
    detect_negation_or_antonym_conflict,
    detect_numeric_and_fact_conflicts,
)
from app.core.hallucination_detector import audit_citations
from app.schemas.common import EvidencePassageInput


def test_year_conflict_detected():
    conflicts = detect_numeric_and_fact_conflicts(
        "Python was first released in 2001.",
        "Python was first released in 1991 as Python 0.9.0.",
    )
    assert len(conflicts) >= 1
    assert "2001" in conflicts[0] and "1991" in conflicts[0]


def test_percentage_conflict_detected():
    conflicts = detect_numeric_and_fact_conflicts(
        "Students need 35% attendance for end-semester examinations.",
        "Students must maintain a minimum of 75% attendance for end-semester examinations.",
    )
    assert len(conflicts) >= 1
    assert "35" in conflicts[0] and "75" in conflicts[0]


def test_complexity_conflict_detected():
    conflicts = detect_numeric_and_fact_conflicts(
        "Merge sort has O(n^2) worst-case time complexity.",
        "Merge sort guarantees O(n log n) worst-case time complexity.",
    )
    assert len(conflicts) >= 1


def test_negation_and_antonym_conflict():
    has_conflict, signals = detect_negation_or_antonym_conflict(
        "Tuples in Python are mutable ordered sequences.",
        "Tuples in Python are immutable ordered sequences.",
    )
    assert has_conflict is True
    assert signals


def test_citation_audit_flags_fabricated_citation():
    passages = [
        EvidencePassageInput(
            passage_id="REF-PY-01",
            document_id="DOC-PY101",
            document_title="CS101 Python",
            page_number=4,
            text="Python was released in 1991.",
        )
    ]
    claims = ClaimExtractor().extract(
        "Python was released in 1991 [REF-PY-01]. Python runs on mars [FAKE-DOC-999]."
    )
    checks, invalid_ids = audit_citations(claims, passages)
    assert len(checks) == 2
    assert any(c.is_valid and c.marker == "[REF-PY-01]" for c in checks)
    assert any(not c.is_valid and c.marker == "[FAKE-DOC-999]" for c in checks)
    assert len(invalid_ids) == 1
