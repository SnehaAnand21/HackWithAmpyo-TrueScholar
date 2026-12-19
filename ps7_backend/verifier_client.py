"""HTTP client connecting PS7 RAG Backend -> Sneha's independent PS2 Verification Engine."""

from typing import Any, Dict, List

import httpx


class PS2VerifierClient:
    """Strictly honours the TRUE SCHOLAR SHARED INTEGRATION CONTRACT."""

    def __init__(self, base_url: str, timeout_sec: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_sec = timeout_sec

    async def check_health(self) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/health")
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            return {
                "status": "unavailable",
                "models_available": False,
                "error": str(exc),
            }

    async def verify(
        self,
        question: str,
        generated_answer: str,
        retrieved_passages: List[Dict[str, Any]],
        citations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        evidence_payload = [
            {
                "passage_id": p["passage_id"],
                "document_id": p["document_id"],
                "document_title": p["document_title"],
                "page_number": p.get("page_number", 1),
                "text": p["text"],
            }
            for p in retrieved_passages
        ]
        payload = {
            "question": question,
            "generated_answer": generated_answer,
            "evidence_passages": evidence_payload,
            "citation_metadata": citations,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_sec) as client:
                resp = await client.post(f"{self.base_url}/verify", json=payload)
                if resp.status_code == 200:
                    return resp.json()
                return {
                    "verification_status": "failed",
                    "reliability_score": None,
                    "trust_verdict": "Verification unavailable",
                    "hallucination_risk": None,
                    "claims": [],
                    "contradictions": [],
                    "overall_explanation": f"PS2 Verification Engine returned HTTP {resp.status_code}.",
                }
        except Exception as exc:
            # Never fabricate a "Trustworthy" fallback when verification service is unreachable!
            return {
                "verification_status": "failed",
                "reliability_score": None,
                "trust_verdict": "Verification unavailable",
                "hallucination_risk": None,
                "claims": [],
                "contradictions": [],
                "overall_explanation": (
                    f"Could not reach PS2 Verification Engine at {self.base_url}: "
                    f"{type(exc).__name__}{f' ({exc})' if str(exc) else ''}"
                ),
            }
