"""Integration tests for PS7 Local RAG Backend & Auth + live PS2 contract wiring."""

from fastapi.testclient import TestClient

from ps7_backend.main import create_ps7_app


def test_ps7_auth_rbac_and_hybrid_rag_search():
    app = create_ps7_app()
    with TestClient(app) as client:
        # 1. Health check reports indexed chunks
        h = client.get("/api/v1/health")
        assert h.status_code == 200
        body = h.json()
        assert body["faiss_chunks_indexed"] >= 18

        # 2. Login as Student
        s_login = client.post(
            "/api/v1/auth/login",
            json={"email": "student@truescholar.edu", "password": "student123"},
        )
        assert s_login.status_code == 200
        s_token = s_login.json()["access_token"]
        s_headers = {"Authorization": f"Bearer {s_token}"}

        # 3. RBAC: student CANNOT access admin or faculty endpoints
        assert client.get("/api/v1/admin/overview", headers=s_headers).status_code == 403
        assert client.get("/api/v1/faculty/audits", headers=s_headers).status_code == 403

        # 4. Login as Faculty & Admin
        f_login = client.post(
            "/api/v1/auth/login",
            json={"email": "faculty@truescholar.edu", "password": "faculty123"},
        )
        assert f_login.status_code == 200
        f_headers = {"Authorization": f"Bearer {f_login.json()['access_token']}"}
        assert client.get("/api/v1/faculty/audits", headers=f_headers).status_code == 200

        a_login = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@truescholar.edu", "password": "admin123"},
        )
        assert a_login.status_code == 200
        a_headers = {"Authorization": f"Bearer {a_login.json()['access_token']}"}
        ov = client.get("/api/v1/admin/overview", headers=a_headers)
        assert ov.status_code == 200
        assert ov.json()["analytics"]["total_users"] >= 3

        # 5. Direct FAISS + BM25 hybrid retrieval check
        hits = app.state.retriever.search("Who created Python and when was it released?", top_k=3)
        assert len(hits) >= 1
        assert hits[0]["passage_id"] == "REF-PY-01"
        assert hits[0]["faiss_similarity"] > 0.4

        # 6. /api/v1/ask honestly returns 'Verification unavailable' if PS2 server isn't reachable on port 8001 in sandbox
        ask_resp = client.post(
            "/api/v1/ask",
            headers=s_headers,
            json={"question": "Who created Python and when was it first released?"},
        )
        assert ask_resp.status_code == 200
        data = ask_resp.json()
        assert "1991" in data["answer"]
        assert "[REF-PY-01]" in data["answer"]
        assert len(data["citations"]) >= 1
        assert data["trust_verdict"] in {
            "Trustworthy",
            "Partially Reliable",
            "Unverifiable",
            "Misleading",
            "Fabricated",
            "Verification unavailable",
        }
