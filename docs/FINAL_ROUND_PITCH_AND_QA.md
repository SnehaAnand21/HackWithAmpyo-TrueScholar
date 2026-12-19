# HackWithAMYPO 2026 Grand Finale — Pitch Script, Team Contributions & Judge Q&A

**Project:** **TrueScholar** (*"Ask. Verify. Trust."*)  
**Team:** Pacers — Easwari Engineering College  
**Event:** Grand Finale — **Monday, 21st December 2026** at SREC, Coimbatore  
**Problem Statements:** **PS2** (*AI Hallucination Detection & Reliability Scoring*) + **PS7** (*Local Database Question Answering*)

---

## 1. Grand Finale Presenters & Team Contributions (Guideline #6)

> **Attending Final Round Presenters (2-Member Team):** **Sneha A** & **Varsha B Kishan**  
> *(Stage 1/2 collaborator credit: Harshini Kishore)*

### Sneha A — Lead Presenter (AI Reliability, Hallucination Detection & Explainability — PS2)
- **Role:** Independent AI Verification Engine (`app/`), Explainability UI, Benchmarking & API Contracts
- **Key Contributions:**
  - Standalone FastAPI verification service exposing **both** the Shared Contract (`POST /verify`, `GET /health`) and the Official PS2 Contract (`POST /api/v1/verify`, `GET /api/v1/health`).
  - **Claim Extraction Engine** (`claim_extractor.py`): sentence splitting preserving exact `start_offset`/`end_offset`, pronoun coreference, factual vs opinion/conversational typing, citation extraction.
  - **Evidence Matching & NLI Engine** (`evidence_matcher.py`, `nli_engine.py`): 100% local `all-MiniLM-L6-v2` + `cross-encoder/nli-deberta-v3-small` on CPU (separating semantic similarity from logical entailment).
  - **Contradiction & Hallucination Detection** (`contradiction_detector.py`, `hallucination_detector.py`): claim-to-source + **cross-source** conflicts, numeric/year/complexity/negation checks, citation auditing.
  - **Scoring, Trust Verdict & XAI** (`reliability_scorer.py`, `trust_classifier.py`, `explainability_engine.py`): transparent mathematical formula (`0–100`), hallucination risk index, 5 verdicts + `Verification unavailable`.
  - **Real Evaluation Harness** (`run_benchmark.py`): `scikit-learn` Precision, Recall, F1, Confusion Matrix, FPR, FNR, Brier/ECE, p50/p95 latency.

### Varsha B Kishan — Co-Presenter (Unified PS7 Platform, Testing & Live Demo)
- **Role:** PS7 Local RAG Portal Demo, Auth/Role Workflows, End-to-End QA & Problem Framing
- **Key Contributions:**
  - Presents the **problem statement**, institutional impact, and **Student / Faculty / Admin** role-based portal workflows (`ps7_backend/` + React UI).
  - Drives the live **PS7 Local RAG** demo: JWT login, course-scoped **FAISS + BM25 hybrid retrieval**, PDF upload & indexing, inline `[PASSAGE_ID]` citations, and Faculty Citation Audit queue.
  - End-to-end QA testing across desktop, tablet, and mobile viewports plus demo scenario validation.

---

## 2. 4-Minute Live Demo Script — Sneha A & Varsha B Kishan (Requirement #8)

| Time | Speaker | What to Show Live on Screen | Key Line to Say |
| --- | --- | --- | --- |
| `0:00–0:30` | **Varsha** | Header / Overview | *"Traditional RAG chatbots give citations, but citations alone don't prove accuracy. TrueScholar audits every AI answer before a student trusts it — 100% offline, zero paid APIs."* |
| `0:30–1:15` | **Varsha** | **AI Chat (PS7+PS2)** → Sign in (`Student Demo`) → Ask *"Who created Python and when was it first released?"* | *"Our PS7 backend runs hybrid FAISS + BM25 search over college notes, generates a cited answer, and automatically sends it to Sneha's PS2 `/verify` engine before delivery."* |
| `1:15–1:55` | **Varsha** | Toggle **Demo: Simulate Hallucination** → Ask *"What is the minimum attendance required for university exams?"* | *"Even when the generator drifts to a wrong policy or invents `[FAKE-DOC-999]`, TrueScholar catches it live in under 2 seconds with red highlights and source proof."* |
| `1:55–2:55` | **Sneha** | **PS2 Verify Lab** → Click Scenarios **2 (Direct Contradiction)**, **4 (Unverifiable)**, and **6 (Cross-Source Conflict)** → Click highlighted span | *"Every score is explainable: DeBERTa-v3 NLI entailment/neutral/contradiction probabilities, exact source page, transparent formula bar chart — and notice Scenario 4 says `Unverifiable`, NOT falsely `Fabricated`."* |
| `2:55–3:30` | **Sneha** | **Metrics** tab + **Health** tab | *"Measured on 36 manually reviewed cases with zero paid APIs: **97.4% Hallucination F1**, **100% Recall**, **0.0% Trustworthy Flagged Rate (11/11)**, **91.7% Contradiction Accuracy**, **452.3 ms mean latency** — 22x faster than the 10-second SLA."* |
| `3:30–4:00` | **Varsha** | **Faculty Audit** (PDF upload + Approve/Flag) & **Admin** tab | *"Faculty can upload new course PDFs straight into the index and audit flagged answers; Admins manage users and verify offline model health. That is Ask. Verify. Trust."* |

---

## 3. High-Probability Judge Questions & Crisp Answers

1. **"Are you calling OpenAI / Gemini / any paid API?"**  
   *No.* Verified with `HF_LOCAL_ONLY=true` (zero outbound network calls at inference). Both models (`all-MiniLM-L6-v2` + `nli-deberta-v3-small`) are open-weight and run locally on CPU.
2. **"Why not just use cosine similarity to check if an answer is right?"**  
   *Similarity measures topical relevance, NOT truth.* `"Python was released in 2001"` has very high similarity to `"Python was released in 1991"`, yet it is factually FALSE. That is why we pair MiniLM retrieval with **DeBERTa-v3 NLI** + numeric/negation checks.
3. **"Is your reliability score a calibrated probability?"**  
   *We explicitly document that it is a transparent evidence-based heuristic (`0–100`), NOT a globally calibrated probability.* We still report Brier Score (`0.1771`) and ECE (`0.2386`) as honest calibration diagnostics.
4. **"What happens if your verification model crashes or isn't loaded?"**  
   *Zero fake fallbacks.* PS2 returns HTTP `503` (`MODEL_UNAVAILABLE`) and PS7 surfaces `"Verification unavailable"` — we NEVER label an unverified answer `"Trustworthy"`.
5. **"What is your false-positive rate on correct answers?"**  
   *0.0% trustworthy flagged rate (11/11 exact `Trustworthy`), and 0/5 `Unverifiable` cases were falsely labeled `Fabricated`.*
6. **"Why did you combine PS2 and PS7?"**  
   *Multiplicative value:* PS7 supplies institutional evidence & citations; PS2 proves whether the generated answer actually matches, contradicts, or overstates those citations.
7. **"What if two college PDFs contradict each other (e.g., 2021 vs 2026 circular)?"**  
   *Our **cross-source contradiction detector** compares retrieved passages bidirectionally and alerts faculty to audit outdated documents — shown live in Scenario 6.*
8. **"How fast does it run? Does it meet the <10s constraint?"**  
   *Yes — **452.3 ms mean / 831.5 ms p95** on CPU (100% of benchmark cases within the 10-second SLA).*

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
