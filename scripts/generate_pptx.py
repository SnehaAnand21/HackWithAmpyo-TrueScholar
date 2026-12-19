"""Generate polished 16:9 Grand Finale PowerPoint Deck: docs/TrueScholar_Grand_Finale_2026.pptx."""

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent

# TrueScholar Stage 2 Pitch Deck Palette
DARK_BG = RGBColor(6, 44, 43)       # #062c2b
TEAL_MID = RGBColor(15, 118, 110)   # #0f766e
ACCENT = RGBColor(0, 184, 148)      # #00b894
LIGHT_BG = RGBColor(244, 248, 247)  # #f4f8f7
WHITE = RGBColor(255, 255, 255)
SLATE = RGBColor(51, 65, 85)        # #334155
MUTED = RGBColor(100, 116, 139)     # #64748b
MINT_SOFT = RGBColor(230, 247, 243) # #e6f7f3
MINT_TEXT = RGBColor(167, 243, 208) # #a7f3d0
BORDER = RGBColor(203, 213, 225)    # #cbd5e1
ORANGE = RGBColor(234, 88, 12)
RED = RGBColor(220, 38, 38)
AMBER = RGBColor(217, 119, 6)
EMERALD = RGBColor(16, 185, 129)


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color, line_color=None, line_w=1.2, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = 0.06
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if line_color:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(line_w)
    else:
        sh.line.fill.background()
    return sh


def add_text(slide, x, y, w, h, text, size=14, color=DARK_BG, bold=False, italic=False, align=PP_ALIGN.LEFT, font="Calibri"):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.color.rgb = color
    r.font.bold = bold
    r.font.italic = italic
    return tb


def add_bullets(slide, x, y, w, h, items, size=13, color=SLATE, space_after=7):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = f"•  {item}"
        r.font.name = "Calibri"
        r.font.size = Pt(size)
        r.font.color.rgb = color
    return tb


def add_header(slide, title, subtitle, slide_num, total=11):
    set_bg(slide, LIGHT_BG)
    add_text(slide, 0.65, 0.38, 10.5, 0.6, title, size=27, bold=True, color=DARK_BG, font="Georgia")
    add_text(slide, 0.65, 0.94, 11.2, 0.35, subtitle, size=12.5, italic=True, color=TEAL_MID)
    add_rect(slide, 0.65, 1.32, 12.0, 0.03, ACCENT, rounded=False)
    add_text(slide, 0.65, 7.05, 9.0, 0.3, "TrueScholar  •  Ask. Verify. Trust.  •  HackWithAMYPO 2026 Grand Finale  •  Team Pacers", size=9, color=MUTED)
    add_text(slide, 11.9, 7.05, 0.8, 0.3, f"{slide_num} / {total}", size=9, bold=True, color=TEAL_MID, align=PP_ALIGN.RIGHT)


def build_deck() -> None:
    report = json.loads((ROOT / "reports" / "evaluation_report.json").read_text(encoding="utf-8"))
    hal = report["hallucination_detection"]
    con = report["contradiction_detection"]
    lat = report["latency_ms"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # --- SLIDE 1: TITLE ---
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, DARK_BG)
    # Decorative circles
    c1 = s1.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.0), Inches(-1.2), Inches(5.0), Inches(5.0))
    c1.fill.solid(); c1.fill.fore_color.rgb = RGBColor(11, 61, 59); c1.line.fill.background()
    c2 = s1.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.6), Inches(3.9), Inches(4.2), Inches(4.2))
    c2.fill.solid(); c2.fill.fore_color.rgb = RGBColor(12, 74, 70); c2.line.fill.background()

    add_text(s1, 0.8, 0.85, 8.0, 0.35, "HACKWITHAMYPO 2026  •  GRAND FINALE  •  21 DECEMBER 2026", size=11, bold=True, color=ACCENT)
    add_text(s1, 0.8, 1.25, 8.0, 0.35, "Sri Ramakrishna Engineering College (SREC), Coimbatore", size=12, color=MINT_TEXT)
    add_text(s1, 0.8, 2.0, 8.5, 1.1, "TrueScholar", size=58, bold=True, color=WHITE, font="Georgia")
    add_text(s1, 0.8, 3.05, 8.0, 0.5, "Ask. Verify. Trust.", size=22, italic=True, color=ACCENT, font="Georgia")
    add_text(s1, 0.8, 3.6, 8.5, 0.45, "Reliable Educational AI Assistant with Hallucination Detection", size=15, color=WHITE)

    # PS Badges
    add_rect(s1, 0.8, 4.35, 6.2, 0.55, RGBColor(9, 54, 52), ACCENT, 1.2)
    add_text(s1, 1.0, 4.46, 5.9, 0.35, "PS2 — AI Hallucination Detection & Reliability Scoring", size=12, bold=True, color=WHITE)
    add_rect(s1, 0.8, 5.02, 6.2, 0.55, RGBColor(9, 54, 52), ACCENT, 1.2)
    add_text(s1, 1.0, 5.13, 5.9, 0.35, "PS7 — Local Database Question Answering (Hybrid RAG)", size=12, bold=True, color=WHITE)

    # Team card
    add_rect(s1, 7.6, 4.25, 4.9, 1.75, RGBColor(9, 54, 52), ACCENT, 1.5)
    add_text(s1, 7.9, 4.40, 4.3, 0.3, "TEAM PACERS  •  EASWARI ENGINEERING COLLEGE", size=10, bold=True, color=ACCENT)
    add_text(s1, 7.9, 4.78, 4.3, 0.4, "Grand Finale Presenters:", size=11, bold=True, color=MINT_TEXT)
    add_text(s1, 7.9, 5.08, 4.3, 0.8, "•  Sneha A (Lead — PS2 Trust Engine)\n•  Varsha B Kishan (Co-Presenter — PS7 & Demo)\n•  Stage 1/2 collaborator: Harshini Kishore", size=11, color=WHITE)

    # Value prop footer
    add_rect(s1, 0.8, 6.2, 11.7, 0.72, RGBColor(4, 30, 29), None)
    add_text(s1, 1.05, 6.36, 11.2, 0.42, "Value Proposition: A 100% offline, zero-paid-API educational AI assistant that answers from institutional notes and audits every claim for hallucinations, contradictions, and fake citations before delivery.", size=11.5, color=MINT_TEXT)

    # --- SLIDE 2: PROBLEM UNDERSTANDING ---
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Problem Understanding", "Why educational AI needs an independent trust layer", 2)

    add_rect(s2, 0.65, 1.7, 5.85, 2.35, WHITE, BORDER, 1.0)
    add_text(s2, 0.95, 1.9, 5.2, 0.4, "Who Is Affected?", size=16, bold=True, color=TEAL_MID)
    add_bullets(s2, 0.95, 2.4, 5.2, 1.5, [
        "Students relying on AI answers for exams & policies",
        "Faculty & mentors auditing AI-generated study aids",
        "Colleges & universities safeguarding academic integrity",
        "LMS platforms needing automated pre-delivery checks",
    ])

    add_rect(s2, 6.8, 1.7, 5.85, 2.35, DARK_BG, ACCENT, 1.5)
    add_text(s2, 7.1, 1.9, 5.2, 0.4, "What Is Broken Today?", size=16, bold=True, color=ACCENT)
    add_bullets(s2, 7.1, 2.4, 5.2, 1.5, [
        "Fluent AI chatbots fabricate dates, rules, and citations",
        "Traditional RAG returns links but never verifies truth",
        "Students cannot tell verified facts from hallucinations",
        "No explainable trust layer sits between LLM & learner",
    ], color=WHITE)

    add_rect(s2, 0.65, 4.35, 5.85, 2.35, WHITE, BORDER, 1.0)
    add_text(s2, 0.95, 4.55, 5.2, 0.4, "Why It Matters", size=16, bold=True, color=TEAL_MID)
    add_bullets(s2, 0.95, 5.05, 5.2, 1.5, [
        "One wrong attendance/fee policy harms student standing",
        "Silent hallucinations erode institutional trust in AI",
        "Critical domains demand auditable, traceable proof",
    ])

    add_rect(s2, 6.8, 4.35, 5.85, 2.35, MINT_SOFT, TEAL_MID, 1.2)
    add_text(s2, 7.1, 4.55, 5.2, 0.4, "Core Design Mandate", size=16, bold=True, color=DARK_BG)
    add_bullets(s2, 7.1, 5.05, 5.2, 1.5, [
        "100% open-weight, self-hosted local inference",
        "Zero paid third-party APIs; fully offline at runtime",
        "CPU-compatible within <= 8 GB RAM and < 10s latency",
        "Mandatory span-level explainability on every verdict",
    ], color=DARK_BG)

    # --- SLIDE 3: PROPOSED SOLUTION ---
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Proposed Solution — TrueScholar", "Unifying PS7 Knowledge Retrieval with PS2 Reliability Verification", 3)

    add_rect(s3, 0.65, 1.75, 5.85, 2.5, WHITE, TEAL_MID, 1.4)
    add_text(s3, 0.95, 1.95, 5.2, 0.4, "PS7 — Knowledge & Retrieval", size=16, bold=True, color=TEAL_MID)
    add_bullets(s3, 0.95, 2.45, 5.2, 1.7, [
        "PDF/TXT/MD upload + PyMuPDF page-preserving chunking",
        "Hybrid FAISS vector + BM25 keyword search (RRF fusion)",
        "Grounded local answer synthesis + optional Ollama LLM",
        "Inline [PASSAGE_ID] citations + Student/Faculty/Admin RBAC",
    ])

    add_rect(s3, 6.8, 1.75, 5.85, 2.5, DARK_BG, ACCENT, 1.6)
    add_text(s3, 7.1, 1.95, 5.2, 0.4, "PS2 — Reliability Verification", size=16, bold=True, color=ACCENT)
    add_bullets(s3, 7.1, 2.45, 5.2, 1.7, [
        "Atomic claim extraction with exact character offsets",
        "MiniLM relevance matching + DeBERTa-v3 NLI entailment",
        "Claim-to-source AND cross-source contradiction detection",
        "Citation auditing + interpretable 0–100 score & XAI",
    ], color=WHITE)

    add_text(s3, 0.65, 4.55, 12.0, 0.35, "Every Verified Answer Ships With", size=15, bold=True, color=DARK_BG)
    badges = ["Cited Answer", "Inline Highlights", "Reliability (0–100)", "Hallucination Risk", "Contradiction Report", "Trust Verdict"]
    for i, label in enumerate(badges):
        bx = 0.65 + (i % 3) * 2.55
        by = 5.0 + (i // 3) * 0.78
        add_rect(s3, bx, by, 2.38, 0.62, MINT_SOFT, TEAL_MID, 1.1)
        add_text(s3, bx + 0.08, by + 0.16, 2.22, 0.35, label, size=11.5, bold=True, color=DARK_BG, align=PP_ALIGN.CENTER)

    add_text(s3, 8.6, 4.55, 4.0, 0.35, "5 Project Trust Verdicts", size=15, bold=True, color=DARK_BG)
    verdicts = [
        ("Trustworthy", EMERALD),
        ("Partially Reliable", TEAL_MID),
        ("Unverifiable", AMBER),
        ("Misleading", ORANGE),
        ("Fabricated", RED),
    ]
    for i, (vl, vc) in enumerate(verdicts):
        vy = 4.98 + i * 0.39
        add_rect(s3, 8.6, vy, 0.22, 0.3, vc, None, rounded=False)
        add_text(s3, 8.95, vy + 0.02, 3.3, 0.28, vl, size=11.5, bold=True, color=SLATE)

    # --- SLIDE 4: SYSTEM ARCHITECTURE ---
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "System Architecture", "Standalone PS2 Verification Engine integrated cleanly with PS7 Hybrid RAG", 4)
    arch_img = ROOT / "docs" / "architecture_diagram.png"
    if arch_img.exists():
        s4.shapes.add_picture(str(arch_img), Inches(0.6), Inches(1.48), width=Inches(12.1))
    add_rect(s4, 0.65, 6.45, 12.0, 0.48, DARK_BG, None)
    add_text(s4, 0.85, 6.55, 11.6, 0.3, "Dual API Contracts:  Shared (POST /verify, GET /health)   •   Official PS2 (POST /api/v1/verify, GET /api/v1/health)   •   Unified PS7 (POST /api/v1/ask)", size=10.5, bold=True, color=MINT_TEXT, align=PP_ALIGN.CENTER)

    # --- SLIDE 5: VERIFICATION PIPELINE & FORMULA ---
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "PS2 Deep Dive — How Verification Works", "Multi-signal NLI + deterministic factual checks (never cosine similarity alone)", 5)
    stages = [
        ("1. Claim\nExtraction", "Exact spans & offsets,\npronoun coreference,\nfactual vs opinion"),
        ("2. Evidence\nMatching", "all-MiniLM-L6-v2\nfocused sentence excerpt\n(relevance ≠ truth)"),
        ("3. DeBERTa-v3\nNLI", "Entailment / Neutral /\nContradiction probs\n(local CPU inference)"),
        ("4. Contradiction\n& Audit", "Claim-source + cross-\nsource, year/%/O(n),\nfake citation detection"),
        ("5. Score &\nExplain (XAI)", "Transparent 0–100\nformula, 5 verdicts,\ngrounded citations"),
    ]
    for i, (title, desc) in enumerate(stages):
        sx = 0.62 + i * 2.48
        add_rect(s5, sx, 1.85, 2.22, 1.85, DARK_BG if i in (2, 4) else WHITE, ACCENT if i in (2, 4) else TEAL_MID, 1.5)
        add_text(s5, sx + 0.12, 2.0, 1.98, 0.65, title, size=13.5, bold=True, color=ACCENT if i in (2, 4) else DARK_BG, align=PP_ALIGN.CENTER)
        add_text(s5, sx + 0.12, 2.72, 1.98, 0.85, desc, size=10.2, color=WHITE if i in (2, 4) else SLATE, align=PP_ALIGN.CENTER)

    add_rect(s5, 0.65, 4.15, 12.0, 1.15, DARK_BG, ACCENT, 1.4)
    add_text(s5, 0.95, 4.30, 11.4, 0.3, "TRANSPARENT RELIABILITY SCORE FORMULA (NOT A BLACK BOX)", size=10.5, bold=True, color=ACCENT)
    add_text(s5, 0.95, 4.65, 11.4, 0.45, "score = clamp(0.60·R_support + 0.20·Coverage + 0.20·EvidenceStrength − 0.50·R_contradiction − 0.10·Uncertainty − P_cross, 0, 1) × 100", size=12, bold=True, color=WHITE, font="Consolas")

    add_rect(s5, 0.65, 5.55, 12.0, 1.1, MINT_SOFT, TEAL_MID, 1.1)
    add_text(s5, 0.95, 5.72, 11.4, 0.78, "Key Honesty Guarantees:\n•  Neutral/insufficient evidence is classified as 'Unverifiable' — NEVER falsely accused of being 'Fabricated'.\n•  If local ML models fail or are missing, the API returns HTTP 503 ('Verification unavailable') — zero dummy 'Trustworthy' fallbacks.\n•  Scores are explicitly documented as transparent evidence-based heuristics (not falsely claimed globally calibrated probabilities).", size=11, color=DARK_BG)

    # --- SLIDE 6: REAL MEASURED BENCHMARK ---
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Real Evaluation & Benchmark Results", f"Genuine scikit-learn metrics on {report['dataset_size']} manually reviewed cases (100% offline CPU — v1.0.1)", 6)

    kpis = [
        ("Hallucination F1", f"{hal['f1_score']*100:.1f}%", f"P {hal['precision']*100:.1f}% · R {hal['recall']*100:.1f}%", EMERALD),
        ("Trustworthy Flagged", f"{hal['trustworthy_flagged_rate']*100:.1f}%", "11 / 11 exact!", TEAL_MID),
        ("5-Class Accuracy", f"{report['overall_accuracy']*100:.1f}%", f"Macro F1 {report['macro_f1']*100:.1f}%", TEAL_MID),
        ("Contradiction Acc.", f"{con['accuracy']*100:.1f}%", f"F1 {con['f1_score']*100:.1f}%", ORANGE),
        ("Mean / p95 Latency", f"{lat['mean']:.0f} ms", f"p95 {lat['p95']:.0f} ms (<10s)", DARK_BG),
    ]
    for i, (klabel, kval, ksub, kcol) in enumerate(kpis):
        kx = 0.65 + i * 2.43
        add_rect(s6, kx, 1.55, 2.28, 1.18, WHITE, kcol, 1.6)
        add_text(s6, kx + 0.1, 1.68, 2.08, 0.25, klabel.upper(), size=8.8, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
        add_text(s6, kx + 0.1, 1.94, 2.08, 0.45, kval, size=24, bold=True, color=kcol, align=PP_ALIGN.CENTER)
        add_text(s6, kx + 0.1, 2.41, 2.08, 0.25, ksub, size=9.5, color=SLATE, align=PP_ALIGN.CENTER)

    bchart = ROOT / "docs" / "benchmark_chart.png"
    if bchart.exists():
        s6.shapes.add_picture(str(bchart), Inches(0.65), Inches(2.88), width=Inches(12.0))

    # --- SLIDE 7: KEY STAKEHOLDER FEATURES ---
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Key Features — Unified Role-Based Portal", "Purpose-built responsive MVP (desktop, tablet & mobile) for every stakeholder", 7)
    cards = [
        ("S", "Student Features", TEAL_MID, [
            "Natural-language AI chat with course filter",
            "Conversation history (SQLite persisted)",
            "Inline citations + Trust Badge + Risk score",
            "Clickable span highlights & proof excerpts",
            "Live 'Simulate Hallucination' demo toggle",
        ]),
        ("F", "Faculty Features", DARK_BG, [
            "Upload PDF/TXT/MD → FAISS + BM25 index",
            "Document inventory & one-click removal",
            "Citation & hallucination audit trail",
            "Approve / Flag review workflow",
            "Live verdict distribution analytics chart",
        ]),
        ("A", "Admin Features", RGBColor(51, 65, 85), [
            "JWT + bcrypt RBAC user management",
            "Live role updates (student/faculty/admin)",
            "PS7 hybrid index & chunk diagnostics",
            "PS2 model readiness & RAM monitoring",
            "Zero-paid-API offline sovereignty check",
        ]),
        ("AI", "AI & Verification Features", ACCENT, [
            "Hybrid FAISS + BM25 RRF retrieval",
            "Atomic claim extraction + coreference",
            "Local DeBERTa-v3 NLI entailment",
            "Claim-to-source & cross-source conflicts",
            "Fake citation auditing + XAI explanations",
        ]),
    ]
    for i, (badge, title, col, items) in enumerate(cards):
        cx = 0.65 + (i % 2) * 6.15
        cy = 1.65 + (i // 2) * 2.55
        add_rect(s7, cx, cy, 5.88, 2.3, WHITE, BORDER, 1.1)
        circ = s7.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx + 0.25), Inches(cy + 0.22), Inches(0.5), Inches(0.5))
        circ.fill.solid(); circ.fill.fore_color.rgb = col; circ.line.fill.background()
        add_text(s7, cx + 0.25, cy + 0.30, 0.5, 0.35, badge, size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text(s7, cx + 0.9, cy + 0.28, 4.6, 0.4, title, size=15.5, bold=True, color=DARK_BG)
        add_bullets(s7, cx + 0.3, cy + 0.82, 5.3, 1.35, items, size=11.5, space_after=4)

    # --- SLIDE 8: TECH STACK ---
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Tech Stack", "Local-first, open-weight, zero-paid-API, container-ready", 8)
    stacks = [
        ("Frontend", ["React 18 + TypeScript", "TailwindCSS (responsive)", "Recharts visualizations", "Vite + GitHub Pages showcase"]),
        ("Backend", ["FastAPI (async Python)", "Pydantic v2 contracts", "JWT + bcrypt RBAC auth", "Dual REST APIs (/verify, /api/v1)"]),
        ("AI / NLP Models", ["all-MiniLM-L6-v2 (~90 MB)", "nli-deberta-v3-small (~560 MB)", "PyTorch CPU + Transformers", "Optional Ollama Llama 3 / Mistral"]),
        ("Retrieval & Data", ["FAISS IndexFlatIP + BM25Okapi", "Reciprocal Rank Fusion (RRF)", "PyMuPDF PDF extraction", "SQLite (zero external DB)"]),
        ("Evaluation & QA", ["scikit-learn metrics & CM", "23/23 pytest unit+int tests", "OpenAPI 3.1 + Postman", "Brier / ECE diagnostics"]),
        ("Deployment", ["Dockerfile (PS2 + PS7 + UI)", "docker-compose.yml", "Windows start_all.ps1", "HF_LOCAL_ONLY=true offline"]),
    ]
    for i, (heading, items) in enumerate(stacks):
        sx = 0.65 + (i % 3) * 4.1
        sy = 1.7 + (i // 3) * 2.45
        add_rect(s8, sx, sy, 3.85, 2.15, DARK_BG, ACCENT, 1.2)
        add_text(s8, sx + 0.25, sy + 0.22, 3.35, 0.38, heading, size=15, bold=True, color=ACCENT)
        add_bullets(s8, sx + 0.25, sy + 0.72, 3.35, 1.3, items, size=11.5, color=WHITE, space_after=5)

    # --- SLIDE 9: WHAT MAKES US DIFFERENT ---
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "What Makes TrueScholar Different", "Answer verification is not an afterthought — it is the core", 9)

    add_rect(s9, 0.65, 1.8, 5.7, 3.6, WHITE, BORDER, 1.2)
    add_text(s9, 0.95, 2.05, 5.1, 0.4, "Traditional RAG / Single-Prompt LLM Judge", size=15, bold=True, color=MUTED)
    add_bullets(s9, 0.95, 2.65, 5.1, 2.4, [
        "Generates fluent answers with attached links",
        "Assumes retrieved links prove factual truth",
        "No atomic claim-level verification",
        "No cross-source contradiction detection",
        "No fake citation auditing",
        "No transparent score or trust badge",
    ], size=12.5, space_after=8)

    add_rect(s9, 6.95, 1.8, 5.7, 3.6, DARK_BG, ACCENT, 1.8)
    add_text(s9, 7.25, 2.05, 5.1, 0.4, "TrueScholar (Unified PS2 + PS7)", size=15, bold=True, color=ACCENT)
    add_bullets(s9, 7.25, 2.65, 5.1, 2.4, [
        "Generates cited answer from local FAISS+BM25",
        "Independently verifies every extracted claim",
        "DeBERTa-v3 NLI + numeric/negation conflict checks",
        "Detects cross-source document contradictions",
        "Audits inline citations for invented references",
        "Shows explainable score, badge & exact page proof",
    ], size=12.5, color=WHITE, space_after=8)

    add_rect(s9, 0.65, 5.75, 12.0, 0.85, ACCENT, None)
    add_text(s9, 0.85, 5.98, 11.6, 0.45, "“Every AI answer is audited before delivery.”", size=20, bold=True, italic=True, color=DARK_BG, align=PP_ALIGN.CENTER, font="Georgia")

    # --- SLIDE 10: LIVE DEMO SCENARIOS ---
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "6 Verified Live Demo Scenarios (6 / 6 Pass)", "Demonstrating real verification intelligence — live offline in ~0.3–1.1 seconds", 10)
    demo_cards = [
        ("1. Correct Answer", "Trustworthy • 98.9/100", "All 3 Python claims entailed by [REF-PY-01] with exact page refs.", EMERALD),
        ("2. Direct Contradiction", "Fabricated • 0.0/100", "Flags 2001 vs 1991 year mismatch & mutable vs immutable tuples.", RED),
        ("3. Partially Supported", "Partially Reliable • 69.4", "Separates true O(log n) claim from unsupported quantum MIT claim.", TEAL_MID),
        ("4. Insufficient Evidence", "Unverifiable • 30.5/100", "Refuses to guess hostel Wi-Fi speed — never cries Fabricated!", AMBER),
        ("5. Fabricated Citation", "Fabricated • 0.0/100", "Catches invented [FAKE-DOC-999] + altered 35% vs 75% policy.", RED),
        ("6. Cross-Source Conflict", "Misleading • 0.0/100", "Alerts faculty: 2021 circular (20/80) conflicts with 2026 (40/60)!", ORANGE),
    ]
    for i, (t, badge, desc, col) in enumerate(demo_cards):
        dx = 0.65 + (i % 3) * 4.08
        dy = 1.75 + (i // 3) * 2.35
        add_rect(s10, dx, dy, 3.82, 2.05, WHITE, col, 1.8)
        add_text(s10, dx + 0.22, dy + 0.22, 3.38, 0.35, t, size=14, bold=True, color=DARK_BG)
        add_rect(s10, dx + 0.22, dy + 0.65, 2.85, 0.36, MINT_SOFT if col in (EMERALD, TEAL_MID) else RGBColor(254, 242, 242), col, 0.8)
        add_text(s10, dx + 0.28, dy + 0.71, 2.73, 0.26, badge, size=10.5, bold=True, color=DARK_BG, align=PP_ALIGN.CENTER)
        add_text(s10, dx + 0.22, dy + 1.15, 3.38, 0.75, desc, size=11, color=SLATE)

    # --- SLIDE 11: TEAM, LINKS & IMPACT ---
    s11 = prs.slides.add_slide(blank)
    set_bg(s11, DARK_BG)
    add_text(s11, 0.7, 0.55, 11.9, 0.6, "Impact, Deliverables & Thank You", size=30, bold=True, color=WHITE, font="Georgia")
    add_rect(s11, 0.7, 1.22, 11.9, 0.04, ACCENT, rounded=False)

    add_rect(s11, 0.7, 1.6, 5.75, 2.75, RGBColor(9, 54, 52), ACCENT, 1.4)
    add_text(s11, 1.0, 1.8, 5.15, 0.35, "Grand Finale Presenters — Team Pacers", size=14, bold=True, color=ACCENT)
    add_bullets(s11, 1.0, 2.28, 5.15, 1.9, [
        "Sneha A — Lead Presenter (PS2 Verification Engine, NLI, Scoring, XAI & Benchmarks)",
        "Varsha B Kishan — Co-Presenter (PS7 Local RAG Portal, Role Workflows & QA Demo)",
        "Stage 1/2 Collaborator: Harshini Kishore",
        "Easwari Engineering College  •  SREC Coimbatore",
    ], size=12, color=WHITE, space_after=8)

    add_rect(s11, 6.85, 1.6, 5.75, 2.75, RGBColor(9, 54, 52), ACCENT, 1.4)
    add_text(s11, 7.15, 1.8, 5.15, 0.35, "Expected Impact & Future Scope", size=14, bold=True, color=ACCENT)
    add_bullets(s11, 7.15, 2.28, 5.15, 1.9, [
        "Safer AI learning & higher student/faculty trust",
        "Extensible trust layer for Healthcare, Law & Finance",
        "Future: Voice assistant, multilingual regional QA",
        "Future: Moodle / Canvas plugin & Instructor Copilot",
    ], size=12, color=WHITE, space_after=8)

    add_rect(s11, 0.7, 4.7, 11.9, 1.65, RGBColor(4, 30, 29), ACCENT, 1.2)
    add_text(s11, 1.0, 4.9, 11.3, 0.35, "OPEN-SOURCE SUBMISSION & INTERACTIVE SHOWCASE", size=10.5, bold=True, color=ACCENT)
    add_text(s11, 1.0, 5.3, 11.3, 0.9, "GitHub Repo:  https://github.com/SnehaAnand21/HackWithAmpyo-TrueScholar  (Release: v1.0.1)\nLive Offline-Ready Showcase:  https://snehaanand21.github.io/HackWithAmpyo-TrueScholar/\nIncludes: Source Code • Dockerfile / Compose • OpenAPI • Postman • Model Card • Real Eval Report • Architecture Diagram", size=12, color=WHITE)

    add_text(s11, 0.7, 6.65, 11.9, 0.45, "THANK YOU  •  TrueScholar: Ask. Verify. Trust.", size=18, bold=True, color=ACCENT, align=PP_ALIGN.CENTER, font="Georgia")

    out_path = ROOT / "docs" / "TrueScholar_Grand_Finale_2026.pptx"
    prs.save(str(out_path))
    print(f"Saved polished 11-slide PPTX -> {out_path}")


if __name__ == "__main__":
    build_deck()
