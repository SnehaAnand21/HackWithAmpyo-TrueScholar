"""Drop-in integration client for Harshini's FastAPI RAG Backend (Developer 1).

Uses the exact TRUE SCHOLAR SHARED INTEGRATION CONTRACT:
    POST http://localhost:8001/verify
    GET  http://localhost:8001/health
"""

from typing import Any, Dict, List, Optional

import httpx


class TrueScholarVerifierClient:
    """Async/sync client calling Sneha's independent Verification Engine."""

    def __init__(self, base_url: str = "http://127.0.0.1:8001", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def health(self) -> Dict[str, Any]:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(f"{self.base_url}/health")
            resp.raise_for_status()
            return resp.json()

    async def verify_async(
        self,
        question: str,
        generated_answer: str,
        evidence_passages: List[Dict[str, Any]],
        citation_metadata: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "question": question,
            "generated_answer": generated_answer,
            "evidence_passages": evidence_passages,
        }
        if citation_metadata is not None:
            payload["citation_metadata"] = citation_metadata

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/verify", json=payload)
            if resp.status_code == 503:
                # Never fabricate a "Trustworthy" fallback on verification outage!
                return {
                    "verification_status": "failed",
                    "reliability_score": None,
                    "trust_verdict": "Verification unavailable",
                    "hallucination_risk": None,
                    "claims": [],
                    "contradictions": [],
                    "error": resp.json(),
                }
            resp.raise_for_status()
            return resp.json()


if __name__ == "__main__":
    import asyncio, json

    client = TrueScholarVerifierClient()
    print("Health:", json.dumps(client.health(), indent=2))
    sample = asyncio.run(
        client.verify_async(
            question="Who created Python and when was it first released?",
            generated_answer="Python was created by Guido van Rossum. It was first released in 1991.",
            evidence_passages=[
                {
                    "passage_id": "REF-PY-01",
                    "document_id": "DOC-PY101",
                    "document_title": "CS101 Introduction to Python Programming",
                    "page_number": 4,
                    "text": "Python was created by Guido van Rossum at CWI. It was first released in 1991 as Python 0.9.0.",
                }
            ],
        )
    )
    print("Verification:", json.dumps(sample, indent=2))
