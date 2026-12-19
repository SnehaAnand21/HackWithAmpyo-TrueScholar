"""Regenerate docs/benchmark_chart.png and docs/offline_demo/recorded_data.json from live v1.0.1 engine."""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def render_benchmark_chart() -> None:
    report = json.loads((ROOT / "reports" / "evaluation_report.json").read_text(encoding="utf-8"))
    hal = report["hallucination_detection"]
    con = report["contradiction_detection"]
    cm = np.array(report["confusion_matrix"])
    labels = ["Trustworthy", "Partial", "Unverifiable", "Misleading", "Fabricated"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.15, 1]})
    fig.patch.set_facecolor("#f4f8f7")

    # Bar chart
    names = ["5-Class\nAccuracy", "Macro\nF1", "Halluc.\nPrecision", "Halluc.\nRecall", "Halluc.\nF1", "Contra.\nAccuracy"]
    vals = [
        report["overall_accuracy"] * 100,
        report["macro_f1"] * 100,
        hal["precision"] * 100,
        hal["recall"] * 100,
        hal["f1_score"] * 100,
        con["accuracy"] * 100,
    ]
    colors = ["#0f766e", "#0d9488", "#0284c7", "#059669", "#00b894", "#ea580c"]
    bars = ax1.bar(names, vals, color=colors, width=0.62, edgecolor="none", zorder=3)
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("Percentage (%)", fontsize=10, color="#334155")
    ax1.set_title(
        f"Measured Metrics ({report['dataset_size']} Reviewed Cases, Offline CPU)",
        fontsize=12.5, fontweight="bold", color="#062c2b", pad=12,
    )
    ax1.set_facecolor("#ffffff")
    ax1.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 2.2, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#062c2b")

    # Confusion Matrix
    im = ax2.imshow(cm, cmap="YlGn", vmin=0, vmax=max(1, int(cm.max())))
    ax2.set_xticks(range(len(labels)))
    ax2.set_yticks(range(len(labels)))
    ax2.set_xticklabels(labels, rotation=28, ha="right", fontsize=8.8, color="#334155")
    ax2.set_yticklabels(labels, fontsize=8.8, color="#334155")
    ax2.set_xlabel("Predicted Verdict", fontsize=10, color="#334155", fontweight="bold")
    ax2.set_ylabel("Actual Verdict", fontsize=10, color="#334155", fontweight="bold")
    ax2.set_title("5-Class Confusion Matrix", fontsize=12.5, fontweight="bold", color="#062c2b", pad=12)

    thresh = cm.max() * 0.55
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax2.text(
                j, i, str(int(cm[i, j])),
                ha="center", va="center",
                fontsize=11, fontweight="bold",
                color="#ffffff" if cm[i, j] >= thresh else "#062c2b",
            )

    fig.tight_layout(pad=2.0)
    out = ROOT / "docs" / "benchmark_chart.png"
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved updated benchmark chart -> {out} (Halluc F1={hal['f1_score']*100:.1f}%)")


def record_offline_demos() -> None:
    from app.api.shared_routes import project_to_shared_response
    from app.config import get_settings
    from app.core.model_manager import ModelManager
    from app.core.pipeline import VerificationPipeline
    from app.schemas.common import EvidencePassageInput

    settings = get_settings()
    mm = ModelManager(settings)
    mm.load_all()
    if not mm.is_ready:
        raise RuntimeError("Local ML models not loaded!")
    pipeline = VerificationPipeline(settings, mm)

    scenarios = json.loads((ROOT / "data" / "demo_scenarios.json").read_text(encoding="utf-8"))
    recorded = []
    for sc in scenarios:
        passages = [EvidencePassageInput(**p) for p in sc["evidence_passages"]]
        internal = pipeline.verify(
            question=sc["question"],
            generated_answer=sc["generated_answer"],
            evidence_passages=passages,
            check_cross_source=True,
        )
        shared = project_to_shared_response(internal, sc["generated_answer"])
        recorded.append(
            {
                "id": sc["id"],
                "title": sc["title"],
                "tag": sc["tag"],
                "description": sc["description"],
                "question": sc["question"],
                "generated_answer": sc["generated_answer"],
                "evidence_passages": sc["evidence_passages"],
                "result": shared.model_dump(mode="json"),
            }
        )
        print(
            f"Captured {sc['id']} -> {shared.trust_verdict.value} "
            f"({shared.reliability_score}) in {shared.processing_time_ms:.1f} ms"
        )

    out_dir = ROOT / "docs" / "offline_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "recorded_data.json"
    report = json.loads((ROOT / "reports" / "evaluation_report.json").read_text(encoding="utf-8"))
    payload = {
        "snapshot_note": (
            "Genuine outputs recorded from TrueScholar v1.0.1 running 100% locally offline "
            "(HF_LOCAL_ONLY=true, all-MiniLM-L6-v2 + cross-encoder/nli-deberta-v3-small). "
            "For live arbitrary-text inference, run scripts/start_all.ps1 locally."
        ),
        "version": "1.0.1",
        "scenarios": recorded,
        "evaluation": report,
    }
    out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved -> {out_file}")


if __name__ == "__main__":
    render_benchmark_chart()
    record_offline_demos()
