# TrueScholar Integration Guide (Harshini ↔ Sneha)

This guide enables Developer 1 (**Harshini Kishore**) to plug Sneha's independent AI Reliability Verification Engine into her FastAPI RAG backend without modifying internal verification code.

## Base URL
- Local development: `http://127.0.0.1:8001`
- Docker Compose: `http://verifier:8001`
- Interactive Swagger docs: `http://127.0.0.1:8001/docs`
- Exported OpenAPI spec: `integration/openapi.yaml`
- Postman collection: `integration/postman_collection.json`

## Endpoints Summary

| Contract | Method | Path | Purpose |
| --- | --- | --- | --- |
| **Shared (Harshini ↔ Sneha)** | `POST` | `/verify` | Full claim-level verification (score `0–100`) |
| **Shared (Harshini ↔ Sneha)** | `GET` | `/health` | Service status, model availability, RAM |
| **Official PS2 Eval** | `POST` | `/api/v1/verify` | Official PS2 contract (score `0.0–1.0`) |
| **Official PS2 Eval** | `GET` | `/api/v1/health` | PS2 health check |
| **Dashboard / Utilities** | `GET` | `/api/v1/sources` | List local trusted reference store |
| **Dashboard / Utilities** | `POST` | `/api/v1/upload-document` | Parse PDF/TXT/MD via PyMuPDF into passages |
| **Dashboard / Utilities** | `GET` | `/api/v1/dashboard` | Health + analytics + recent audit logs + eval |
| **Dashboard / Utilities** | `GET` | `/api/v1/analytics` | Aggregate reliability & latency metrics |
| **Dashboard / Utilities** | `GET` | `/api/v1/evaluation` | Latest real scikit-learn benchmark report |

## Shared Contract Example (`POST /verify`)

See `integration/sample_request_shared.json` and `integration/sample_response_shared.json`.
Drop-in Python client: `integration/harshini_client_example.py`.

## HTTP Error Codes

| HTTP Status | Error Code | Meaning | Required Caller Action |
| --- | --- | --- | --- |
| `400` | `UNSUPPORTED_FILE` | Invalid/empty uploaded file | Prompt user for `.pdf`, `.txt`, `.md` |
| `422` | `INVALID_REQUEST` | Request failed Pydantic validation | Fix payload schema |
| `503` | `MODEL_UNAVAILABLE` | Local MiniLM/DeBERTa models not loaded | Return `"Verification unavailable"` — **never** show `"Trustworthy"` |
| `500` | `INTERNAL_ERROR` | Unexpected pipeline failure | Log & mark response unverified |

## Expected Runtime Behavior
- **CPU latency:** typically `< 2 seconds` for 1–5 claims and 1–5 passages (well below the 10s SLA).
- **Offline mode:** run `python scripts/download_models.py` once, then set `HF_LOCAL_ONLY=true`.
- **Zero dummy fallbacks:** if verification cannot run, the API returns HTTP `503` or `verification_status: "failed"` with `trust_verdict: "Verification unavailable"`.
