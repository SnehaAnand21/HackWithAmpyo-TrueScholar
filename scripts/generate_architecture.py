"""Generate publication-grade Architecture Diagram (PNG + PDF) for Final Round submission."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


def _box(ax, x, y, w, h, title, subtitle="", fc="#ffffff", ec="#0f766e", tc="#062c2b", lw=1.6, fs=9.5):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.14",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(patch)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.63, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc)
        sub_color = "#a7f3d0" if fc == "#062c2b" else "#475569"
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=fs - 1.9, color=sub_color)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc)


def _arrow(ax, x1, y1, x2, y2, color="#0f766e"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, mutation_scale=13),
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(14, 7.5), dpi=200)
    fig.patch.set_facecolor("#f4f8f7")
    ax.set_facecolor("#f4f8f7")
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7.5)
    ax.axis("off")

    # Header
    ax.text(0.6, 7.02, "TrueScholar — AI Reliability Verification Engine Architecture", fontsize=17, fontweight="bold", color="#062c2b")
    ax.text(0.6, 6.66, "Team Pacers | Easwari Engineering College | HackWithAMYPO 2026 Grand Finale (PS2 + PS7 Integration)", fontsize=9.8, color="#0f766e")

    # Upstream container (Harshini's PS7 RAG)
    upstream = FancyBboxPatch((0.45, 4.15), 2.8, 2.05, boxstyle="round,pad=0.05,rounding_size=0.18", facecolor="#ecfeff", edgecolor="#0891b2", lw=1.5, ls="--")
    ax.add_patch(upstream)
    ax.text(1.85, 5.95, "UPSTREAM (Harshini — PS7)", ha="center", fontsize=8.5, fontweight="bold", color="#0e7490")
    _box(ax, 0.72, 5.1, 2.25, 0.65, "Local RAG & LLM", "FAISS + BM25 + Citations", fc="#ffffff", ec="#0891b2", fs=8.8)
    _box(ax, 0.72, 4.3, 2.25, 0.62, "LMS / Student Query", "Question + Draft Answer", fc="#ffffff", ec="#0891b2", fs=8.8)

    # API Layer
    _box(ax, 3.7, 4.5, 2.25, 1.35, "FastAPI Gateway", "POST /verify (Shared)\nPOST /api/v1/verify (PS2)\nGET /health", fc="#062c2b", ec="#00b894", tc="#ffffff", fs=8.8)
    _arrow(ax, 2.97, 5.42, 3.7, 5.25, "#0891b2")
    _arrow(ax, 2.97, 4.61, 3.7, 4.95, "#0891b2")

    # Main Engine Container (Sneha's PS2)
    engine = FancyBboxPatch((3.55, 1.3), 7.25, 2.75, boxstyle="round,pad=0.05,rounding_size=0.18", facecolor="#ffffff", edgecolor="#0f766e", lw=2.0)
    ax.add_patch(engine)
    ax.text(7.55, 3.82, "AI RELIABILITY ENGINE  (Sneha A — PS2  •  Local Open-Weight Models)", ha="center", fontsize=8.0, fontweight="bold", color="#062c2b")

    # Row 1 inside engine
    _box(ax, 3.8, 2.75, 1.95, 0.85, "Claim Extractor", "Spans & Offsets\nCoreference + Type", fc="#f0fdfa", ec="#0f766e", fs=8.5)
    _box(ax, 6.2, 2.75, 2.0, 0.85, "Evidence Matcher", "all-MiniLM-L6-v2\nTop-k Ranking + Pages", fc="#f0fdfa", ec="#0f766e", fs=8.5)
    _box(ax, 8.65, 2.75, 1.95, 0.85, "DeBERTa-v3 NLI", "Entailment / Neutral\nContradiction Probs", fc="#f0fdfa", ec="#0f766e", fs=8.5)

    # Row 2 inside engine
    _box(ax, 3.8, 1.55, 1.95, 0.85, "Contradiction Det.", "Claim-Source + Cross\nNumeric/Negation/NLI", fc="#fff7ed", ec="#ea580c", fs=8.5)
    _box(ax, 6.2, 1.55, 2.0, 0.85, "Hallucination Det.", "Citation Audit + Rules\n5 Claim Verdicts", fc="#fef2f2", ec="#dc2626", fs=8.5)
    _box(ax, 8.65, 1.55, 1.95, 0.85, "Scorer & Trust Clf.", "Formula 0-100 + Risk\n5 Trust Labels", fc="#ecfdf5", ec="#059669", fs=8.5)

    # Arrows inside engine
    _arrow(ax, 4.82, 4.5, 4.77, 3.6, "#062c2b")
    _arrow(ax, 5.75, 3.17, 6.2, 3.17)
    _arrow(ax, 8.2, 3.17, 8.65, 3.17)
    _arrow(ax, 9.62, 2.75, 9.62, 2.55)
    ax.plot([9.62, 4.77], [2.55, 2.55], color="#0f766e", lw=1.4)
    _arrow(ax, 4.77, 2.55, 4.77, 2.40)
    _arrow(ax, 5.75, 1.97, 6.2, 1.97)
    _arrow(ax, 8.2, 1.97, 8.65, 1.97)

    # Explainability & Output
    _box(ax, 11.2, 4.45, 2.35, 1.4, "Explainability\nEngine (XAI)", "Grounded Reasons\nFlagged Spans\nNo Invented Citations", fc="#062c2b", ec="#00b894", tc="#ffffff", fs=8.8)
    _box(ax, 11.2, 2.45, 2.35, 1.35, "React Trust\nDashboard", "Inline Span Highlight\nNLI Inspector & Charts\nBenchmark Metrics", fc="#ffffff", ec="#0f766e", fs=8.8)
    _arrow(ax, 10.6, 1.97, 11.0, 1.97, "#059669")
    ax.plot([11.0, 11.0], [1.97, 5.15], color="#059669", lw=1.6)
    _arrow(ax, 11.0, 5.15, 11.2, 5.15, "#059669")
    _arrow(ax, 12.37, 4.45, 12.37, 3.8, "#059669")

    # Storage & Eval Row
    _box(ax, 0.45, 1.55, 2.7, 1.35, "SQLite Storage", "Trusted Reference Store\nVerification Audit Logs\nEvaluation Run History", fc="#ffffff", ec="#475569", fs=8.6)
    _arrow(ax, 3.55, 2.22, 3.15, 2.22, "#475569")

    _box(ax, 11.2, 0.65, 2.35, 1.25, "Evaluation Harness", "scikit-learn Metrics\nConfusion Matrix / FPR\nLatency p50 & p95", fc="#f8fafc", ec="#475569", fs=8.5)
    _arrow(ax, 9.62, 1.55, 9.62, 0.95, "#475569")
    _arrow(ax, 9.62, 0.95, 11.2, 0.95, "#475569")

    # Footer constraints strip
    strip = FancyBboxPatch((0.45, 0.42), 10.35, 0.62, boxstyle="round,pad=0.02,rounding_size=0.1", facecolor="#062c2b", edgecolor="#062c2b")
    ax.add_patch(strip)
    ax.text(5.62, 0.73, "Zero Paid APIs  •  CPU-Compatible (<= 8 GB RAM)  •  Fully Offline Inference  •  < 10s Target Latency  •  Mandatory Explainability", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#5eead4")

    out_dir = Path(__file__).resolve().parent.parent / "docs"
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / "architecture_diagram.png"
    pdf_path = out_dir / "architecture_diagram.pdf"
    fig.savefig(png_path, bbox_inches="tight", dpi=200)
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Generated {png_path} and {pdf_path}")


if __name__ == "__main__":
    main()
