# HackWithAMYPO 2026 Grand Finale — Pitch Script, Team Contributions & Judge Q&A

**Project:** **TrueScholar** (*"Ask. Verify. Trust."*)  
**Team:** Pacers — Easwari Engineering College  
**Event:** Grand Finale — **Monday, 21st December 2026** at SREC, Coimbatore  
**Problem Statements:** **PS2** (*AI Hallucination Detection & Reliability Scoring*) + **PS7** (*Local Database Question Answering*)

---

## 1. Respective Team Contributions (Preparation Guideline #6)

### Harshini Kishore — Developer 1 (Platform & PS7 Local RAG)
- **Role:** Student/Faculty/Admin Portal, Authentication, Knowledge Base Ingestion & Hybrid Retrieval (`ps7_backend/` + Role UI)
- **Key Contributions:**
  - JWT + `bcrypt` RBAC authentication (`student`, `faculty`, `admin`) with 3 instant demo accounts.
  - PyMuPDF PDF/TXT/MD upload pipeline, sentence-boundary chunking, page-number preservation.
  - Hybrid dense vector search (FAISS `IndexFlatIP` / exact L2-normalized NumPy IP fallback on Windows Python 3.14) + `BM25Okapi` keyword search fused via **Reciprocal Rank Fusion (RRF)**.
  - Local grounded answer generation (`POST /api/v1/ask`) with inline `[PASSAGE_ID]` citations & optional Ollama (`llama3`/`mistral`) adapter.
  - Student AI Chat (with conversation history), Faculty Audit Queue & Docs Manager, Admin User/System Console.

### Sneha A — Developer 2 (AI Reliability, Hallucination Detection & Explainability — PS2)
- **Role:** Independent AI Verification Engine (`app/`), Explainability UI, Benchmarking & API Contracts
- **Key Contributions:**
  - Standalone FastAPI verification service exposing **both** the Shared Contract (`POST /verify`, `GET /health`) and the Official PS2 Contract (`POST /api/v1/verify`, `GET /api/v1/health`).
  - **Claim Extraction Engine** (`claim_extractor.py`): sentence splitting preserving exact `start_offset`/`end_offset`, pronoun coreference, factual vs opinion/conversational typing, citation extraction.
  - **Evidence Matching & NLI Engine** (`evidence_matcher.py`, `nli_engine.py`): 100% local `all-MiniLM-L6-v2` + `cross-encoder/nli-deberta-v3-small` on CPU (separating semantic similarity from logical entailment).
  - **Contradiction & Hallucination Detection** (`contradiction_detector.py`, `hallucination_detector.py`): claim-to-source + **cross-source** conflicts, numeric/year/complexity/negation checks, citation auditing.
  - **Scoring, Trust Verdict & XAI** (`reliability_scorer.py`, `trust_classifier.py`, `explainability_engine.py`): transparent mathematical formula (`0–100`), hallucination risk index, 5 verdicts + `Verification unavailable`.
  - **Real Evaluation Harness** (`run_benchmark.py`): `scikit-learn` Precision, Recall, F1, Confusion Matrix, FPR, FNR, Brier/ECE, p50/p95 latency.

### Varsha B Kishan — Team Member
- **Role:** UI/UX Testing, Evaluation Support & Final Round Presentation *(adjust/confirm specific role before presenting)*
- **Key Contributions:**
  - Supports end-to-end QA testing across Student, Faculty, Admin, and Explainability views.
  - Assists with dataset/scenario validation, documentation review, and live Final Round demonstration coordination.

---

## 2. 4-Minute Live Demo Script (Requirement #8 & Grand Finale)

| Time | Speaker | What to Show Live on Screen | Key Line to Say |
| --- | --- | --- | --- |
| `0:00–0:30` | Harshini | Title / Problem slide or Header | *"Traditional RAG chatbots give citations, but citations alone don't prove accuracy. TrueScholar audits every AI answer before delivery."* |
| `0:30–1:15` | Harshini | **Student AI Chat** → Sign in (`Student Demo`) → Ask *"Who created Python and when was it first released?"* | *"Our PS7 backend runs hybrid dense + BM25 search, generates a cited answer, and automatically sends it to Sneha's PS2 `/verify` engine — under 1 second, 100% offline."* |
| `1:15–1:55` | Harshini | Toggle **Demo: Simulate Hallucination** → Ask *"What is the minimum attendance required for university exams?"* | *"Even when the generator drifts to a wrong policy or invents `[FAKE-DOC-999]`, PS2 catches it instantly — red highlights, source proof, zero blind trust."* |
| `1:55–2:55` | Sneha | **PS2 Verify Lab** → Click Scenarios **2 (Contradiction)**, **4 (Unverifiable)**, and **6 (Cross-Source Conflict)** → Click highlighted span | *"Every score is explainable: DeBERTa-v3 NLI entailment/neutral/contradiction probabilities, exact source page, transparent formula bar chart — and notice Scenario 4 says `Unverifiable`, NOT falsely `Fabricated`."* |
| `2:55–3:30` | Sneha | **Evaluation Metrics** tab + **Models & Health** tab | *"Measured on 36 manually reviewed cases with zero paid APIs: **95.0% Hallucination F1**, **100% Recall**, **91.7% Contradiction Accuracy**, **279.6 ms mean latency** — 35x faster than the 10-second SLA."* |
| `3:30–4:00` | Harshini | **Faculty Audit** (approve/flag a flagged answer) & **Admin Console** | *"Faculty can audit and upload new course PDFs straight into the index; Admins monitor users, index health, and offline sovereignty. That is Ask. Verify. Trust."* |

---

## 3. High-Probability Judge Questions & Crisp Answers

1. **"Are you calling OpenAI / Gemini / any paid API?"**  
   *No.* Verified with `HF_LOCAL_ONLY=true` (zero outbound network calls at inference). Both models (`all-MiniLM-L6-v2` + `nli-deberta-v3-small`) are open-weight and run locally on CPU.
2. **"Why not just use cosine similarity to check if an answer is right?"**  
   *Similarity measures topical relevance, NOT truth.* `"Python was released in 2001"` has very high similarity to `"Python was released in 1991"`, yet it is factually FALSE. That is why we pair MiniLM retrieval with **DeBERTa-v3 NLI** + numeric/negation checks.
3. **"Is your reliability score a calibrated probability?"**  
   *We explicitly document that it is a transparent evidence-based heuristic (`0–100`), NOT a globally calibrated probability.* We still report Brier Score (`0.1776`) and ECE (`0.2347`) as honest calibration diagnostics.
4. **"What happens if your verification model crashes or isn't loaded?"**  
   *Zero fake fallbacks.* PS2 returns HTTP `503` (`MODEL_UNAVAILABLE`) and PS7 surfaces `"Verification unavailable"` — we NEVER label an unverified answer `"Trustworthy"`.
5. **"What is your false-positive rate on correct answers?"**  
   *9.1% trustworthy flagged rate (10/11 exact `Trustworthy`), and 0/5 `Unverifiable` cases were falsely labeled `Fabricated`.*
6. **"Why did you combine PS2 and PS7?"**  
   *Multiplicative value:* PS7 supplies institutional evidence & citations; PS2 proves whether the generated answer actually matches, contradicts, or overstates those citations.
7. **"What if two college PDFs contradict each other (e.g., 2021 vs 2026 circular)?"**  
   *Our **cross-source contradiction detector** compares retrieved passages bidirectionally and alerts faculty to audit outdated documents — shown live in Scenario 6.*
8. **"How fast does it run? Does it meet the <10s constraint?"**  
   *Yes — **279.6 ms mean / ~380 ms p95** on CPU (100% of benchmark cases within the 10-second SLA).*

---

## 4. Final Pre-Travel Checklist (Dec 21st — SREC Coimbatore)
- [x] Source code & Git history (`master`, clean commits)
- [x] `README.md` with exact setup & run commands
- [x] `Dockerfile`s & `docker-compose.yml`
- [x] `docs/architecture_diagram.png` & `.pdf`
- [x] `integration/openapi.yaml` & `postman_collection.json`
- [x] `docs/MODEL_CARD.md` & `docs/SCORING_FORMULA.md`
- [x] `reports/EVALUATION_REPORT.md` (real measured metrics)
- [x] `docs/FINAL_SUMMARY_ONE_PAGER.md`
- [x] `docs/FINAL_ROUND_PITCH_AND_QA.md` (this file)
- [ ] **Record 3–5 min demo video** (OBS or `Win + G`) using the script above
- [ ] Keep offline Hugging Face cache intact (`C:\Users\user\.cache\huggingface\hub`)
- [ ] Bring laptop charger, college ID, and USB/cloud backup zip of repo
