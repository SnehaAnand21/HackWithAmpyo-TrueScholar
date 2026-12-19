# TrueScholar — AI Reliability, Hallucination Detection & Explainability Engine

> **"Ask. Verify. Trust."** — *Every AI answer is audited before delivery.*  
> **HackWithAMYPO 2026 Grand Finale (21 Dec 2026, SREC Coimbatore)**  
> **Team Pacers** — Easwari Engineering College  
> **Grand Finale Presenters:** Sneha A (Lead — PS2 Verification Engine) · Varsha B Kishan (Co-Presenter — PS7 Portal & Demo)  
> *(Stage 1/2 collaborator: Harshini Kishore)*  
> **Problem Statements:** PS2 (*AI Hallucination Detection & Reliability Scoring*) + PS7 (*Local Database Question Answering*)

### Quick Links for Judges
- **Live Interactive Showcase (Offline-Ready GitHub Pages):** https://snehaanand21.github.io/HackWithAmpyo-TrueScholar/
- **Grand Finale Presentation Deck (`.pptx`):** [docs/TrueScholar_Grand_Finale_2026.pptx](docs/TrueScholar_Grand_Finale_2026.pptx)
- **Measured Benchmark Report (`97.4%` Hallucination F1 · `0.0%` Trustworthy FPR):** [reports/EVALUATION_REPORT.md](reports/EVALUATION_REPORT.md)
- **Architecture Diagram (PDF):** [docs/architecture_diagram.pdf](docs/architecture_diagram.pdf)
- **Pitch Script & Judge Q&A:** [docs/FINAL_ROUND_PITCH_AND_QA.md](docs/FINAL_ROUND_PITCH_AND_QA.md)

---

## Key Guarantees
- **100% Local & Open-Weight** — Zero paid third-party APIs (`sentence-transformers/all-MiniLM-L6-v2` + `cross-encoder/nli-deberta-v3-small`).
- **CPU-Compatible (≤ 8 GB RAM)** — No GPU assumed; offline-ready via `HF_LOCAL_ONLY=true`.
- **< 10s Target Latency** — Tracked on every response and benchmarked in `reports/EVALUATION_REPORT.md`.
- **Mandatory Explainability** — Exact character-offset claim highlighting, DeBERTa-v3 NLI distributions, MiniLM similarity vs entailment separation, citation auditing, and transparent mathematical scoring.
- **Honest Verification** — Never fabricates dummy scores on model failure; returns `Verification unavailable` (HTTP `503`) if local models are missing, and distinguishes `Unverifiable` (insufficient evidence) from `Fabricated`.
- **Dual API Contracts** — Serves **both** the Shared Integration Contract (`POST /verify`, `GET /health`) and the Official HackWithAMYPO PS2 Contract (`POST /api/v1/verify`, `GET /api/v1/health`).

---

## Architecture (All 14 Modules Implemented)

1. `app/main.py` — Independent FastAPI service, config, logging, CORS, error handlers, health checks
2. `app/core/claim_extractor.py` — Claim extraction, exact offsets, statement typing, pronoun coreference
3. `app/core/evidence_matcher.py` — Local MiniLM semantic embeddings & top-k passage ranking
4. `app/core/nli_engine.py` — Local DeBERTa-v3 NLI inference & multi-evidence aggregation
5. `app/core/hallucination_detector.py` — Evidence-grounded claim verdicts & citation auditing
6. `app/core/contradiction_detector.py` — Claim-to-source + cross-source contradiction detection
7. `app/core/reliability_scorer.py` — Transparent mathematical score (0–100) & hallucination risk (0–1)
8. `app/core/trust_classifier.py` — 5 trust verdicts + `Verification unavailable`
9. `app/core/explainability_engine.py` — Grounded, citation-safe explanations & recommendations
10. `app/storage/database.py` — SQLite audit logs, trusted reference store & evaluation history
11. `app/api/shared_routes.py` & `app/api/ps2_routes.py` — Complete dual-contract REST API
12. `app/evaluation/run_benchmark.py` — Real scikit-learn evaluation & latency benchmarking harness
13. `tests/` — Unit & integration `pytest` suite covering all modules and edge cases
14. `dashboard/` — React + TypeScript + TailwindCSS + Recharts Explainability & Trust Dashboard

---

## Quick Start (Windows PowerShell)

### 1. Setup Python Environment & Download Local Models
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
Copy-Item .env.example .env
python scripts/download_models.py
```

### 2. Run Verification API (`http://127.0.0.1:8001`)
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```
Swagger UI: http://127.0.0.1:8001/docs

### 3. Run React Explainability Dashboard (`http://127.0.0.1:5173`)
```powershell
cd dashboard
npm.cmd install
npm.cmd run dev
```

Or launch both with one command:
```powershell
.\scripts\start_all.ps1
```

### 4. One-Command Docker Startup
```bash
docker-compose up --build
```

### 5. Run Tests & Real Benchmark Evaluation
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m app.evaluation.run_benchmark
```

---

## Submission Artifacts Checklist (Official PS2 PDF)
- [x] Source code with clean modular structure (`app/`, `dashboard/`, `tests/`)
- [x] `README.md` with exact setup & run instructions
- [x] `Dockerfile` & `docker-compose.yml` for one-command startup
- [x] OpenAPI spec (`integration/openapi.yaml`) & Postman collection (`integration/postman_collection.json`)
- [x] Architecture diagram (`docs/architecture_diagram.png` & `.pdf`)
- [x] Model / technique card (`docs/MODEL_CARD.md`)
- [x] Real evaluation report (`reports/EVALUATION_REPORT.md` & `reports/evaluation_report.json`)
- [x] Scoring formula & trust rules (`docs/SCORING_FORMULA.md`)
- [x] One-page final summary (`docs/FINAL_SUMMARY_ONE_PAGER.md`)
- [x] Teammate integration guide & Python client (`docs/INTEGRATION_GUIDE.md`, `integration/harshini_client_example.py`)
