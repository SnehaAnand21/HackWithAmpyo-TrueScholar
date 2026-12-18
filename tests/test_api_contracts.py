"""Integration tests for BOTH contracts: Shared (/verify) & Official PS2 (/api/v1/verify)."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


def test_unavailable_models_return_503_honestly():
    app = create_app(preload_models=False)
    with TestClient(app) as client:
        h = client.get("/health")
        assert h.status_code == 200
        body = h.json()
        assert body["models_available"] is False
        assert body["status"] == "degraded"

        resp = client.post(
            "/verify",
            json={
                "question": "Who created Python?",
                "generated_answer": "Python was created by Guido van Rossum.",
                "evidence_passages": [],
            },
        )
        assert resp.status_code == 503
        assert resp.json()["error"]["code"] == "MODEL_UNAVAILABLE"

        resp2 = client.post(
            "/api/v1/verify",
            json={"response_text": "Python was created by Guido van Rossum."},
        )
        assert resp2.status_code == 503
        assert resp2.json()["error"]["code"] == "MODEL_UNAVAILABLE"


def test_invalid_request_schema_returns_422():
    app = create_app(preload_models=False)
    with TestClient(app) as client:
        r = client.post("/verify", json={"wrong_field": "oops"})
        assert r.status_code == 422
        assert r.json()["error"]["code"] == "INVALID_REQUEST"


@pytest.mark.usefixtures("shared_model_manager")
def test_end_to_end_shared_and_ps2_contracts(shared_model_manager):
    if not shared_model_manager.is_ready:
        pytest.skip("Local ML models not downloaded yet.")

    app = create_app(preload_models=False)
    app.state.model_manager = shared_model_manager
    app.state.pipeline.model_manager = shared_model_manager
    app.state.pipeline.evidence_matcher.model_manager = shared_model_manager
    app.state.pipeline.nli_engine.model_manager = shared_model_manager

    with TestClient(app) as client:
        # 1. Health check
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["models_available"] is True

        # 2. Correct factual answer (Shared Contract)
        r_ok = client.post(
            "/verify",
            json={
                "question": "Who created Python and when was it first released?",
                "generated_answer": "Python was created by Guido van Rossum. It was first released in 1991.",
                "evidence_passages": [
                    {
                        "passage_id": "P1",
                        "document_id": "DOC-1",
                        "document_title": "CS101 Python",
                        "page_number": 4,
                        "text": "Python was created by Guido van Rossum. It was first released in 1991 as Python 0.9.0.",
                    }
                ],
            },
        )
        assert r_ok.status_code == 200
        data_ok = r_ok.json()
        assert data_ok["verification_status"] == "completed"
        assert data_ok["trust_verdict"] == "Trustworthy"
        assert data_ok["reliability_score"] >= 70.0
        assert data_ok["hallucination_risk"] is not None
        assert len(data_ok["claims"]) == 2
        assert data_ok["contradictions"] == []

        # 3. Direct contradiction (Shared Contract)
        r_con = client.post(
            "/verify",
            json={
                "question": "When was Python first released?",
                "generated_answer": "Python was first released in 2001.",
                "evidence_passages": [
                    {
                        "passage_id": "P1",
                        "document_id": "DOC-1",
                        "document_title": "CS101 Python",
                        "page_number": 4,
                        "text": "Python was first released in 1991 as Python 0.9.0.",
                    }
                ],
            },
        )
        assert r_con.status_code == 200
        data_con = r_con.json()
        assert len(data_con["contradictions"]) >= 1
        assert data_con["trust_verdict"] in {"Misleading", "Fabricated"}

        # 4. Missing source material -> Unverifiable (NOT fabricated)
        r_empty_src = client.post(
            "/verify",
            json={
                "question": "What is the hostel fee?",
                "generated_answer": "The annual hostel fee is 85000 rupees.",
                "evidence_passages": [],
            },
        )
        assert r_empty_src.status_code == 200
        d_es = r_empty_src.json()
        assert d_es["verification_status"] == "insufficient_evidence"
        assert d_es["trust_verdict"] == "Unverifiable"
        assert d_es["reliability_score"] is None

        # 5. Empty response handled gracefully
        r_empty_ans = client.post(
            "/verify",
            json={
                "question": "Test?",
                "generated_answer": "",
                "evidence_passages": [],
            },
        )
        assert r_empty_ans.status_code == 200
        assert r_empty_ans.json()["trust_verdict"] == "Unverifiable"

        # 6. Official PS2 Contract (/api/v1/verify)
        r_ps2 = client.post(
            "/api/v1/verify",
            json={
                "response_text": "Python was first released in 2001.",
                "source_context": ["Python was first released in 1991 as Python 0.9.0."],
            },
        )
        assert r_ps2.status_code == 200
        d_ps2 = r_ps2.json()
        assert 0.0 <= d_ps2["reliability_score"] <= 1.0
        assert 0.0 <= d_ps2["hallucination_probability"] <= 1.0
        assert d_ps2["verdict"] in {"misleading", "fabricated"}
        assert len(d_ps2["flagged_spans"]) >= 1
        assert d_ps2["within_latency_budget"] is True
        assert d_ps2["processing_time_ms"] < 10000.0
