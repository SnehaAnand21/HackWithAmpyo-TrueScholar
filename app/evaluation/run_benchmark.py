"""CLI Evaluation & Benchmarking Harness (Module 12 & Official PS2 Requirement #7).

Runs the REAL verification pipeline (local MiniLM + DeBERTa-v3 NLI) against
data/evaluation_dataset.json and outputs genuine measured metrics to reports/.

Usage:
    python -m app.evaluation.run_benchmark
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from app.config import get_settings
from app.core.model_manager import ModelManager
from app.core.pipeline import VerificationPipeline
from app.evaluation.metrics import compute_evaluation_metrics
from app.logging_config import setup_logging
from app.schemas.common import EvidencePassageInput
from app.storage.database import VerificationDatabase

logger = logging.getLogger(__name__)


def _render_markdown_report(report: Dict[str, Any]) -> str:
    hal = report["hallucination_detection"]
    con = report["contradiction_detection"]
    lat = report["latency_ms"]
    cal = report["calibration"]
    labels = report["labels"]
    cm = report["confusion_matrix"]

    lines = [
        "# TrueScholar AI Reliability Engine — Evaluation Report",
        "",
        f"- **Run ID:** `{report['run_id']}`",
        f"- **Timestamp (UTC):** {report['timestamp']}",
        f"- **Dataset Size:** {report['dataset_size']} manually reviewed test cases",
        f"- **Embedding Model:** `{report['models']['embedding_model']}`",
        f"- **NLI Model:** `{report['models']['nli_model']}`",
        f"- **Device:** `{report['models']['device']}` (100% local, zero paid APIs)",
        "",
        "## Headline Measured Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Multi-Class Verdict Accuracy | **{report['overall_accuracy']*100:.1f}%** |",
        f"| Multi-Class Macro F1 | **{report['macro_f1']*100:.1f}%** |",
        f"| Hallucination Detection Precision | **{hal['precision']*100:.1f}%** |",
        f"| Hallucination Detection Recall | **{hal['recall']*100:.1f}%** |",
        f"| Hallucination Detection F1-Score | **{hal['f1_score']*100:.1f}%** |",
        f"| False-Positive Rate (Binary) | **{hal['false_positive_rate']*100:.1f}%** |",
        f"| False-Negative Rate (Binary) | **{hal['false_negative_rate']*100:.1f}%** |",
        f"| Trustworthy Flagged Rate | **{hal['trustworthy_flagged_rate']*100:.1f}%** |",
        f"| Contradiction Detection Accuracy | **{con['accuracy']*100:.1f}%** |",
        f"| Contradiction Detection F1 | **{con['f1_score']*100:.1f}%** |",
        f"| Brier Score (Risk Diagnostic) | {cal['brier_score']} |",
        f"| Expected Calibration Error (ECE) | {cal['ece']} |",
        f"| Mean Inference Latency | **{lat['mean']:.1f} ms** |",
        f"| p50 / p95 Latency | **{lat['median_p50']:.1f} ms / {lat['p95']:.1f} ms** |",
        f"| Within 10s SLA Compliance | **{lat['within_10s_budget_rate']*100:.1f}%** |",
        "",
        "## Confusion Matrix (Rows = Actual, Columns = Predicted)",
        "",
        "| Actual \\ Predicted | " + " | ".join(labels) + " |",
        "| --- | " + " | ".join(["---:" for _ in labels]) + " |",
    ]
    for label, row in zip(labels, cm):
        lines.append(f"| {label} | " + " | ".join(str(x) for x in row) + " |")

    lines.extend(["", "## Error Analysis", ""])
    lines.append(f"- **False Positives ({len(report['false_positives'])}):**")
    for fp in report["false_positives"]:
        lines.append(
            f"  - `{fp['id']}` ({fp['category']}): expected `{fp['expected']}`, predicted `{fp['predicted']}` (score={fp['reliability_score']})"
        )
    if not report["false_positives"]:
        lines.append("  - None.")

    lines.append(f"- **False Negatives ({len(report['false_negatives'])}):**")
    for fn in report["false_negatives"]:
        lines.append(
            f"  - `{fn['id']}` ({fn['category']}): expected `{fn['expected']}`, predicted `{fn['predicted']}` (score={fn['reliability_score']})"
        )
    if not report["false_negatives"]:
        lines.append("  - None.")

    lines.extend([
        "",
        "## Calibration & Honesty Note",
        "",
        "All metrics above were computed by running the actual local MiniLM + DeBERTa-v3 NLI "
        "verification pipeline over `data/evaluation_dataset.json` using `scikit-learn`. "
        "No values are estimated, mocked, or hard-coded.",
        "",
    ])
    return "\n".join(lines)


def run_benchmark() -> Dict[str, Any]:
    settings = get_settings()
    setup_logging(settings.log_level)

    dataset_path = settings.resolve_path(settings.evaluation_dataset_path)
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))

    model_manager = ModelManager(settings)
    model_manager.load_all()
    if not model_manager.is_ready:
        raise RuntimeError(
            "Cannot run benchmark: local embedding and NLI models failed to load. "
            "Check scripts/download_models.py."
        )

    pipeline = VerificationPipeline(settings=settings, model_manager=model_manager)

    records: List[Dict[str, Any]] = []
    logger.info("Running benchmark across %d evaluation cases...", len(cases))

    for case in cases:
        passages = [
            EvidencePassageInput(**p) for p in case.get("evidence_passages", [])
        ]
        result = pipeline.verify(
            question=case["question"],
            generated_answer=case["generated_answer"],
            evidence_passages=passages,
            check_cross_source=True,
        )
        records.append(
            {
                "id": case["id"],
                "category": case["category"],
                "expected_verdict": case["expected_verdict"],
                "expected_hallucinated": bool(case["expected_hallucinated"]),
                "expected_contradiction": bool(case["has_contradiction"]),
                "predicted_verdict": result.trust_verdict.value,
                "reliability_score": result.reliability_score,
                "hallucination_risk": result.hallucination_risk,
                "predicted_contradictions_count": len(result.contradictions),
                "processing_time_ms": result.processing_time_ms,
                "overall_explanation": result.overall_explanation,
                "correct": result.trust_verdict.value == case["expected_verdict"],
            }
        )
        status_char = "OK" if records[-1]["correct"] else "DIFF"
        logger.info(
            "[%s] %s | expected=%-18s | predicted=%-18s | score=%s | %.0f ms",
            status_char,
            case["id"],
            case["expected_verdict"],
            result.trust_verdict.value,
            result.reliability_score,
            result.processing_time_ms,
        )

    metrics = compute_evaluation_metrics(records)
    now = datetime.now(timezone.utc).isoformat()
    report = {
        "run_id": f"BENCH-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}",
        "timestamp": now,
        "models": {
            "embedding_model": settings.embedding_model_name,
            "nli_model": settings.nli_model_name,
            "device": settings.device,
        },
        **metrics,
        "cases": records,
    }

    reports_dir: Path = settings.resolve_path(settings.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    json_path = reports_dir / "evaluation_report.json"
    md_path = reports_dir / "EVALUATION_REPORT.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(_render_markdown_report(report), encoding="utf-8")

    # Persist into SQLite so /api/v1/evaluation and Trust Dashboard display live real data
    db = VerificationDatabase(
        db_path=settings.resolve_path(settings.database_path),
        references_path=settings.resolve_path(settings.trusted_references_path),
    )
    db.save_evaluation_run(report)

    logger.info("Saved evaluation report to %s and %s", json_path, md_path)
    logger.info(
        "SUMMARY -> Accuracy=%.1f%% | MacroF1=%.1f%% | HallucF1=%.1f%% | FPR=%.1f%% | MeanLatency=%.1fms",
        report["overall_accuracy"] * 100,
        report["macro_f1"] * 100,
        report["hallucination_detection"]["f1_score"] * 100,
        report["hallucination_detection"]["false_positive_rate"] * 100,
        report["latency_ms"]["mean"],
    )
    return report


if __name__ == "__main__":
    run_benchmark()
