"""Module 2: Claim Extraction Engine.

Splits an AI-generated answer into independently verifiable atomic claims while:
- Preserving exact original text spans and character offsets (start_offset, end_offset)
- Assigning unique claim IDs (CLM-001, CLM-002, ...)
- Distinguishing factual claims from conversational, opinion, assumption, and inference statements
- Handling multi-sentence factual assertions with light pronoun coreference resolution
- Detecting claims that require multiple pieces of evidence
- Extracting inline citation markers and salient numbers/dates/entities
"""

import re
from typing import List, Optional, Tuple

from app.schemas.common import ExtractedClaim, StatementType

# Abbreviations that should NOT terminate a sentence
_ABBREVIATIONS = {
    "dr", "mr", "mrs", "ms", "prof", "sr", "jr", "vs", "etc", "e.g", "i.e",
    "fig", "eq", "ref", "vol", "no", "pp", "ed", "al", "inc", "ltd", "corp",
    "approx", "est", "dept", "univ", "sec", "ch", "p", "v", "st", "jan", "feb",
    "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
}

_CONVERSATIONAL_PATTERNS = re.compile(
    r"^\s*(?:"
    r"sure|certainly|of course|absolutely|great question|good question|"
    r"happy to help|here is|here are|below is|let me know|hope this helps|"
    r"feel free|please note|if you have|thank you|thanks|hello|hi there|"
    r"in summary|to summarize|overall|as requested|i can help|i would be happy|"
    r"that's a great|let's break|let's look|you can ask"
    r")\b",
    re.IGNORECASE,
)

_QUESTION_ONLY_PATTERN = re.compile(r"\?\s*$")

_OPINION_PATTERNS = re.compile(
    r"\b(?:"
    r"i think|i believe|in my opinion|arguably|subjectively|best programming|"
    r"most beautiful|the worst\b(?!-case)|should probably|ought to|personally|"
    r"amazing|terrible|undoubtedly the best|clearly the greatest|better than every"
    r")\b",
    re.IGNORECASE,
)

_ASSUMPTION_PATTERNS = re.compile(
    r"\b(?:"
    r"assuming|suppose|if we assume|presumably|hypothetically|let us assume|"
    r"for the sake of argument|we can assume|it is assumed"
    r")\b",
    re.IGNORECASE,
)

_INFERENCE_PATTERNS = re.compile(
    r"^\s*(?:"
    r"therefore|thus|hence|consequently|this implies|this suggests|"
    r"it follows that|as a result|we can conclude|this likely means"
    r")\b|\b(?:likely|probably|possibly|might indicate|may suggest)\b",
    re.IGNORECASE,
)

_MULTI_EVIDENCE_MARKERS = re.compile(
    r"\b(?:"
    r"both .+ and|compared to|in contrast to|unlike|whereas|more than|"
    r"less than|higher than|lower than|combined with|as well as|not only .+ but also|"
    r"furthermore|moreover|however|additionally|respectively|difference between"
    r")\b",
    re.IGNORECASE,
)

_CITATION_MARKER_PATTERN = re.compile(
    r"(\[(?:[A-Za-z0-9_-]+(?:\s*,\s*[A-Za-z0-9_-]+)*)\]"
    r"|\((?:[A-Z][A-Za-z]+(?:\s+et\s+al\.)?,?\s+\d{4}[a-z]?)\))"
)

_NUMBER_YEAR_PATTERN = re.compile(
    r"\b(?:\d{4}|\d+(?:\.\d+)?%|\$\d+(?:,\d{3})*(?:\.\d+)?|\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:ms|s|sec|seconds|mb|gb|tb|kb|hz|khz|mhz|ghz|bits|bytes|days|hours|minutes|months|years|credits|marks|weeks|layers|epochs))?)\b",
    re.IGNORECASE,
)

_COMPLEXITY_PATTERN = re.compile(r"\bO\([^)]+\)")

_LEADING_PRONOUN_PATTERN = re.compile(
    r"^(It|Its|This|That|These|Those|They|He|She)\b(?:\s+(is|was|are|were|has|have|had|can|could|will|would|may|might|provides|allows|uses|supports|requires|means|refers|was\s+first))?",
    re.IGNORECASE,
)

# Clauses that can safely be split into atomic factual claims
_CONJUNCTION_SPLIT_PATTERN = re.compile(
    r",\s+(?:and|while|whereas|but)\s+(?=[A-Z0-9]|(?:it|he|she|they|there|the|a|an|this|that)\b)",
    re.IGNORECASE,
)


def _extract_subject_phrase(sentence: str) -> Optional[str]:
    """Heuristically extract the leading grammatical subject for lightweight coreference."""
    cleaned = _CITATION_MARKER_PATTERN.sub("", sentence).strip()
    match = re.match(
        r"^((?:The\s+)?[A-Z][A-Za-z0-9\-/\s]{1,42}?)\s+"
        r"(?:is|was|are|were|has|have|had|uses|used|provides|allows|supports|"
        r"requires|operates|runs|stores|means|refers|was\s+created|was\s+developed|"
        r"was\s+first|consists|computes|performs|implements|includes|enables|handles)\b",
        cleaned,
    )
    if match:
        subj = match.group(1).strip()
        if len(subj.split()) <= 6:
            return subj
    return None


def _resolve_pronoun(claim_text: str, prev_subject: Optional[str]) -> Tuple[str, Optional[str]]:
    """Replace ambiguous leading pronoun (e.g., 'It was released in 1991') with prior subject."""
    if not prev_subject:
        return claim_text, None
    match = re.match(r"^(It|This|That|He|She)\s+", claim_text)
    if not match:
        return claim_text, None
    pronoun = match.group(1)
    # Don't rewrite 'This means', 'This suggests', 'It is important'
    if re.match(r"^(?:It\s+is\s+(?:important|worth|noted|clear|possible)|This\s+(?:means|suggests|implies|shows|is\s+why))", claim_text, re.IGNORECASE):
        return claim_text, None
    resolved = prev_subject + claim_text[len(pronoun) :]
    return resolved, f"Resolved leading pronoun '{pronoun}' -> '{prev_subject}'"


def split_sentences_with_offsets(text: str) -> List[Tuple[str, int, int]]:
    """Split text into (sentence, start_offset, end_offset) preserving EXACT original indices."""
    if not text or not text.strip():
        return []

    spans: List[Tuple[str, int, int]] = []
    n = len(text)
    start = 0

    def _emit(s: int, e: int) -> None:
        raw = text[s:e]
        stripped_left = len(raw) - len(raw.lstrip())
        stripped_right = len(raw) - len(raw.rstrip())
        ns = s + stripped_left
        ne = e - stripped_right
        if ns < ne:
            spans.append((text[ns:ne], ns, ne))

    i = 0
    while i < n:
        ch = text[i]
        # Hard newline break
        if ch == "\n":
            _emit(start, i)
            i += 1
            while i < n and text[i] in "\r\n":
                i += 1
            start = i
            continue

        if ch in ".!?":
            # Skip decimal numbers like 3.14 or versions like 2.0
            if ch == "." and i > 0 and i + 1 < n and text[i - 1].isdigit() and text[i + 1].isdigit():
                i += 1
                continue

            # Skip known abbreviations (e.g., Dr., Fig., e.g., i.e.)
            if ch == ".":
                prefix = text[max(0, i - 10) : i]
                word_match = re.search(r"([A-Za-z\.]+)$", prefix)
                if word_match:
                    token = word_match.group(1).lower().strip(".")
                    if token in _ABBREVIATIONS or (len(token) == 1 and token.isalpha()):
                        i += 1
                        continue

            # Advance through repeated punctuation / closing quotes or brackets
            end = i + 1
            while end < n and text[end] in '.!?"\')]':
                end += 1

            # Check if followed by whitespace + sentence start or EOF
            if end >= n:
                _emit(start, end)
                start = n
                break
            if text[end].isspace():
                j = end
                while j < n and text[j].isspace() and text[j] != "\n":
                    j += 1
                if j >= n or text[j] == "\n" or text[j].isupper() or text[j].isdigit() or text[j] in '"\'(-*[':
                    _emit(start, end)
                    start = j
                    i = j
                    continue

        i += 1

    if start < n:
        _emit(start, n)

    return spans


def _strip_list_prefix(span_text: str, start: int) -> Tuple[str, int]:
    """Remove leading bullet/number markers while keeping start_offset exact."""
    match = re.match(r"^(\s*(?:[-*•]|\d+[.)])\s+)", span_text)
    if match:
        prefix_len = len(match.group(1))
        return span_text[prefix_len:], start + prefix_len
    return span_text, start


def _classify_statement_type(text: str) -> StatementType:
    cleaned = _CITATION_MARKER_PATTERN.sub("", text).strip()
    words = cleaned.split()
    if not cleaned:
        return StatementType.CONVERSATIONAL
    if _QUESTION_ONLY_PATTERN.search(cleaned):
        return StatementType.CONVERSATIONAL
    if _CONVERSATIONAL_PATTERNS.search(cleaned) and len(words) <= 18:
        # Check if there is still a hard factual statement after a greeting colon/comma
        if not re.search(r"\b\d{4}\b|\b\d+%|\bO\(", cleaned):
            return StatementType.CONVERSATIONAL
    if _ASSUMPTION_PATTERNS.search(cleaned):
        return StatementType.ASSUMPTION
    if _OPINION_PATTERNS.search(cleaned):
        return StatementType.OPINION
    if _INFERENCE_PATTERNS.search(cleaned):
        return StatementType.INFERENCE
    if len(words) < 3:
        return StatementType.CONVERSATIONAL
    return StatementType.FACTUAL


def _extract_entities_and_numbers(text: str) -> List[str]:
    items: List[str] = []
    for m in _COMPLEXITY_PATTERN.findall(text):
        items.append(m)
    for m in _NUMBER_YEAR_PATTERN.findall(text):
        val = m.strip()
        if val and val not in items:
            items.append(val)
    return items[:12]


def _split_compound_sentence(
    sent_text: str, start: int, end: int
) -> List[Tuple[str, int, int]]:
    """Split obvious two-clause factual sentences into atomic spans with exact offsets.

    Avoids breaking Oxford-comma enumerations (e.g., 'A, B, C, and D hold simultaneously').
    """
    # Only split moderately long sentences containing clear independent clauses
    if len(sent_text.split()) < 10:
        return [(sent_text, start, end)]

    # Never split Oxford-comma noun lists (multiple commas before 'and')
    if sent_text.count(",") >= 2:
        return [(sent_text, start, end)]

    parts: List[Tuple[str, int, int]] = []
    last = 0
    for match in _CONJUNCTION_SPLIT_PATTERN.finditer(sent_text):
        left = sent_text[last : match.start()].strip()
        right_preview = sent_text[match.end() :].strip()
        # Require both halves to look like independent clauses (not bare noun phrases)
        clause_verb = re.search(
            r"\b(?:is|are|was|were|has|have|had|can|could|will|would|may|might|"
            r"uses|runs|provides|requires|stores|guarantees|means|allows|supports|follows)\b",
            right_preview,
            re.IGNORECASE,
        )
        if len(left.split()) >= 5 and len(right_preview.split()) >= 4 and clause_verb:
            l_off = len(sent_text[last : match.start()]) - len(sent_text[last : match.start()].lstrip())
            parts.append((left, start + last + l_off, start + last + l_off + len(left)))
            last = match.end()

    if not parts:
        return [(sent_text, start, end)]

    tail_raw = sent_text[last:]
    tail_strip = tail_raw.strip()
    if tail_strip:
        t_off = len(tail_raw) - len(tail_raw.lstrip())
        parts.append((tail_strip, start + last + t_off, start + last + t_off + len(tail_strip)))
    return parts if len(parts) > 1 else [(sent_text, start, end)]


class ClaimExtractor:
    """Extracts atomic, span-preserving claims from AI-generated educational answers."""

    def extract(self, generated_answer: str, question: Optional[str] = None) -> List[ExtractedClaim]:
        if not generated_answer or not generated_answer.strip():
            return []

        raw_sentences = split_sentences_with_offsets(generated_answer)
        claims: List[ExtractedClaim] = []
        prev_subject: Optional[str] = None
        claim_counter = 1

        for raw_sent, raw_start, raw_end in raw_sentences:
            sent_text, sent_start = _strip_list_prefix(raw_sent, raw_start)
            sent_end = sent_start + len(sent_text.rstrip())
            sent_text = sent_text.rstrip()
            if not sent_text:
                continue

            # Split compound multi-clause factual assertions when safe
            sub_spans = _split_compound_sentence(sent_text, sent_start, sent_end)

            for sub_text, sub_start, sub_end in sub_spans:
                # Extract inline citation markers before cleaning claim text for NLI
                citations = _CITATION_MARKER_PATTERN.findall(sub_text)
                cleaned_text = re.sub(r"\s+", " ", _CITATION_MARKER_PATTERN.sub("", sub_text)).strip()
                cleaned_text = re.sub(r"\s+([.,;:])", r"\1", cleaned_text)
                if not cleaned_text:
                    continue

                stmt_type = _classify_statement_type(cleaned_text)
                is_verifiable = stmt_type in {StatementType.FACTUAL, StatementType.INFERENCE}

                # Skip greeting prefix noise before resolving coreference
                resolved_text = cleaned_text
                note: Optional[str] = None
                is_multi_sent = False
                if is_verifiable:
                    resolved_text, note = _resolve_pronoun(cleaned_text, prev_subject)
                    if note:
                        is_multi_sent = True

                # Ensure subject update uses original sentence's explicit subject
                subj = _extract_subject_phrase(cleaned_text)
                if subj and is_verifiable:
                    prev_subject = subj

                requires_multi = bool(
                    _MULTI_EVIDENCE_MARKERS.search(cleaned_text)
                    or len(citations) >= 2
                )
                entities_nums = _extract_entities_and_numbers(cleaned_text)

                claims.append(
                    ExtractedClaim(
                        claim_id=f"CLM-{claim_counter:03d}",
                        text=resolved_text,
                        original_span=generated_answer[sub_start:sub_end],
                        start_offset=sub_start,
                        end_offset=sub_end,
                        statement_type=stmt_type,
                        is_verifiable=is_verifiable,
                        requires_multi_evidence=requires_multi,
                        is_multi_sentence=is_multi_sent,
                        cited_markers=citations,
                        entities_or_numbers=entities_nums,
                        decomposition_note=note,
                    )
                )
                claim_counter += 1

        return claims
