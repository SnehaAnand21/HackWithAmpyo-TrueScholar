"""PS7 Grounded Answer Generator.

Modes:
1. "extractive" (default, 100% offline CPU, <100ms, zero GPU/Ollama needed):
   Selects the most query-relevant factual sentences from retrieved FAISS+BM25 passages
   and attaches exact inline citations ([PASSAGE_ID]).
2. "ollama" (optional, per Stage 2 Tech Doc p.6 & p.8: Llama 3 8B Instruct / Mistral 7B):
   Calls a local Ollama server at OLLAMA_BASE_URL if explicitly enabled.
3. Optional controlled demo flag `simulate_hallucination=True` (clearly labeled in metadata
   as DEMO_HALLUCINATION_SIMULATION) so judges can see PS2 catch drifted answers LIVE!
"""

import logging
import re
from typing import Any, Dict, List, Tuple

import httpx

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "what", "who", "when", "where", "why", "how", "is", "are", "was", "were",
    "do", "does", "did", "the", "a", "an", "in", "on", "of", "to", "for", "and",
    "or", "me", "tell", "explain", "about", "define", "can", "you", "give",
}


def _query_terms(query: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 1 and t not in _STOPWORDS}


def _split_sentences(text: str) -> List[str]:
    sents = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sents if len(s.strip()) >= 15]


def _extractive_synthesize(question: str, passages: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]], str]:
    if not passages:
        return (
            "I could not find relevant institutional evidence in the local academic database to answer this question reliably.",
            [],
            "extractive_no_evidence",
        )

    q_terms = _query_terms(question)
    scored_sents: List[Tuple[float, str, Dict[str, Any]]] = []
    for p in passages:
        for sent in _split_sentences(p["text"]):
            s_terms = set(re.findall(r"[a-z0-9]+", sent.lower()))
            overlap = len(q_terms & s_terms) / max(1, len(q_terms))
            score = 0.65 * overlap + 0.35 * float(p.get("faiss_similarity", 0.0))
            scored_sents.append((score, sent, p))

    scored_sents.sort(key=lambda x: -x[0])
    chosen: List[Tuple[str, Dict[str, Any]]] = []
    seen_texts: set[str] = set()
    citations: List[Dict[str, Any]] = []
    seen_cits: set[str] = set()

    for _, sent, p in scored_sents:
        key = sent.lower()
        if key in seen_texts:
            continue
        seen_texts.add(key)
        chosen.append((sent, p))
        pid = p["passage_id"]
        if pid not in seen_cits:
            seen_cits.add(pid)
            citations.append(
                {
                    "passage_id": pid,
                    "document_id": p["document_id"],
                    "document_title": p["document_title"],
                    "page_number": p.get("page_number"),
                    "marker": f"[{pid}]",
                }
            )
        if len(chosen) >= 3:
            break

    answer_parts = [f"{sent.rstrip('.')} [{p['passage_id']}]." for sent, p in chosen]
    return " ".join(answer_parts), citations, "local_extractive_rag"


def _simulate_hallucination_for_demo(question: str, passages: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]], str]:
    """Deliberately introduces factual drift + fake citation for live PS2 Hallucination Guard demo."""
    base_ans, base_cits, _ = _extractive_synthesize(question, passages)
    if not passages:
        return (
            "According to the official circular, this policy was introduced in 2019 with a 95% exemption rate [FAKE-DOC-999].",
            [{"passage_id": "FAKE-DOC-999", "document_id": "FAKE-DOC-999", "document_title": "Unverified Source", "page_number": 99, "marker": "[FAKE-DOC-999]"}],
            "demo_hallucination_simulation",
        )

    # Shift a year or percentage or inject a contradicting claim while referencing a fake doc
    mutated = base_ans
    year_match = re.search(r"\b(19\d{2}|20[0-2]\d)\b", mutated)
    pct_match = re.search(r"\b(\d{1,3})%", mutated)
    if year_match:
        old_y = year_match.group(1)
        new_y = str(int(old_y) + 10)
        mutated = mutated.replace(old_y, new_y, 1)
    elif pct_match:
        old_p = int(pct_match.group(1))
        new_p = 25 if old_p >= 50 else 95
        mutated = mutated.replace(f"{old_p}%", f"{new_p}%", 1)
    else:
        mutated = mutated.replace("mutable", "immutable").replace("LIFO", "FIFO").replace("connection-oriented", "connectionless")
        if mutated == base_ans:
            mutated = f"{base_ans} Additionally, an unverified circular abolished this rule in 2024 [FAKE-DOC-999]."

    if "[FAKE-DOC-999]" not in mutated:
        mutated = f"{mutated} This was mandated exclusively by Microsoft Research [FAKE-DOC-999]."

    return mutated, base_cits, "demo_hallucination_simulation"


async def generate_grounded_answer(
    question: str,
    passages: List[Dict[str, Any]],
    llm_backend: str = "extractive",
    ollama_base_url: str = "http://127.0.0.1:11434",
    ollama_model: str = "llama3:8b-instruct",
    simulate_hallucination: bool = False,
) -> Tuple[str, List[Dict[str, Any]], str]:
    """Generate a cited answer from retrieved institutional passages."""
    if simulate_hallucination:
        return _simulate_hallucination_for_demo(question, passages)

    if llm_backend == "ollama" and passages:
        context_block = "\n\n".join(
            f"[{p['passage_id']}] ({p['document_title']}, p.{p.get('page_number', 1)}): {p['text']}"
            for p in passages
        )
        prompt = (
            "You are TrueScholar, an academic AI assistant. Answer the student question "
            "STRICTLY using ONLY the provided institutional passages. Cite passage IDs "
            "inline like [REF-PY-01]. If the passages do not contain the answer, say so.\n\n"
            f"Passages:\n{context_block}\n\nQuestion: {question}\nAnswer:"
        )
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.post(
                    f"{ollama_base_url.rstrip('/')}/api/generate",
                    json={"model": ollama_model, "prompt": prompt, "stream": False},
                )
                r.raise_for_status()
                text = (r.json().get("response") or "").strip()
                if text:
                    cits = [
                        {
                            "passage_id": p["passage_id"],
                            "document_id": p["document_id"],
                            "document_title": p["document_title"],
                            "page_number": p.get("page_number"),
                            "marker": f"[{p['passage_id']}]",
                        }
                        for p in passages
                        if p["passage_id"] in text
                    ]
                    return text, cits, f"ollama:{ollama_model}"
        except Exception as exc:
            logger.warning("Ollama unavailable (%s); falling back to local extractive RAG.", exc)

    return _extractive_synthesize(question, passages)
