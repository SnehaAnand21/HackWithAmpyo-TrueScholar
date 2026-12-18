"""Unit tests for Module 2: Claim Extraction Engine."""

from app.core.claim_extractor import ClaimExtractor, split_sentences_with_offsets
from app.schemas.common import StatementType


def test_sentence_offsets_exact_slice():
    text = "Python was created by Guido van Rossum. It was first released in 1991."
    spans = split_sentences_with_offsets(text)
    assert len(spans) == 2
    for sent, start, end in spans:
        assert text[start:end] == sent


def test_claim_extractor_coreference_python_example():
    answer = "Python was created by Guido van Rossum. It was first released in 1991."
    extractor = ClaimExtractor()
    claims = extractor.extract(answer, question="Who created Python?")
    assert len(claims) == 2
    assert claims[0].claim_id == "CLM-001"
    assert claims[1].claim_id == "CLM-002"
    assert "Python was created by Guido van Rossum" in claims[0].text
    assert "Python was first released in 1991" in claims[1].text
    assert claims[1].is_multi_sentence is True
    # Exact span preserved in original answer
    assert answer[claims[1].start_offset : claims[1].end_offset] == "It was first released in 1991."


def test_distinguishes_conversational_and_opinion():
    answer = (
        "Great question! Happy to help. "
        "In my opinion, Python is the best programming language ever. "
        "Python was first released in 1991."
    )
    claims = ClaimExtractor().extract(answer)
    types = [c.statement_type for c in claims]
    assert StatementType.CONVERSATIONAL in types
    assert StatementType.OPINION in types
    assert StatementType.FACTUAL in types
    factual = [c for c in claims if c.is_verifiable]
    assert any("1991" in c.text for c in factual)


def test_preserves_abbreviations_and_decimals():
    answer = "Dr. Smith published Fig. 2 showing 3.14 seconds latency in Python 3.11."
    claims = ClaimExtractor().extract(answer)
    assert len(claims) == 1
    assert "3.14" in claims[0].text
    assert answer[claims[0].start_offset : claims[0].end_offset] == answer


def test_empty_answer_returns_empty_list():
    extractor = ClaimExtractor()
    assert extractor.extract("") == []
    assert extractor.extract("   \n\t  ") == []


def test_multi_evidence_and_citation_extraction():
    answer = "Compared to UDP, TCP provides reliable ordered delivery [REF-NET-01] [REF-NET-02]."
    claims = ClaimExtractor().extract(answer)
    assert len(claims) == 1
    assert claims[0].requires_multi_evidence is True
    assert "[REF-NET-01]" in claims[0].cited_markers
    assert "[REF-NET-02]" in claims[0].cited_markers


def test_worst_case_not_misclassified_as_opinion():
    answer = "Binary search requires a sorted array and runs in O(log n) worst-case time complexity."
    claims = ClaimExtractor().extract(answer)
    assert len(claims) == 1
    assert claims[0].statement_type == StatementType.FACTUAL
    assert claims[0].is_verifiable is True


def test_oxford_comma_list_not_broken_into_fragment():
    answer = (
        "A deadlock occurs when mutual exclusion, hold and wait, "
        "no preemption, and circular wait hold simultaneously."
    )
    claims = ClaimExtractor().extract(answer)
    assert len(claims) == 1
    assert claims[0].text == answer
