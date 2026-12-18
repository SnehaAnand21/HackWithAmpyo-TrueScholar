"""Real evaluation metrics computed with scikit-learn (never fabricated)."""

from typing import Any, Dict, List

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def compute_brier_and_ece(
    y_true_binary: List[int],
    y_prob: List[float],
    n_bins: int = 5,
) -> Dict[str, Any]:
    """Compute Brier score and Expected Calibration Error (ECE) for risk estimation."""
    if not y_true_binary or len(y_true_binary) != len(y_prob):
        return {"brier_score": None, "ece": None}
    y_t = np.asarray(y_true_binary, dtype=np.float64)
    y_p = np.clip(np.asarray(y_prob, dtype=np.float64), 0.0, 1.0)
    brier = float(np.mean((y_p - y_t) ** 2))

    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_t)
    for i in range(n_bins):
        if i == n_bins - 1:
            mask = (y_p >= bins[i]) & (y_p <= bins[i + 1])
        else:
            mask = (y_p >= bins[i]) & (y_p < bins[i + 1])
        if np.any(mask):
            acc = float(np.mean(y_t[mask]))
            conf = float(np.mean(y_p[mask]))
            ece += (np.sum(mask) / n) * abs(acc - conf)
    return {
        "brier_score": round(brier, 4),
        "ece": round(float(ece), 4),
        "note": "Diagnostic calibration check on the evaluation set; heuristic scores are not claimed globally calibrated.",
    }


def compute_evaluation_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute full multi-class, binary hallucination, contradiction, and latency metrics."""
    labels = ["Trustworthy", "Partially Reliable", "Unverifiable", "Misleading", "Fabricated"]
    y_true = [r["expected_verdict"] for r in records]
    y_pred = [r["predicted_verdict"] for r in records]

    # Multi-class verdict performance
    acc = accuracy_score(y_true, y_pred)
    macro_f1 = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    cls_report = classification_report(
        y_true, y_pred, labels=labels, output_dict=True, zero_division=0
    )

    # Binary hallucination detection (positive = answer contains hallucination/partial/contradiction/fabrication)
    y_bin_true = [1 if r["expected_hallucinated"] else 0 for r in records]
    y_bin_pred = [
        1
        if r["predicted_verdict"] in {"Partially Reliable", "Misleading", "Fabricated"}
        else 0
        for r in records
    ]
    h_prec = precision_score(y_bin_true, y_bin_pred, zero_division=0)
    h_rec = recall_score(y_bin_true, y_bin_pred, zero_division=0)
    h_f1 = f1_score(y_bin_true, y_bin_pred, zero_division=0)
    tn, fp, fn, tp = confusion_matrix(y_bin_true, y_bin_pred, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0

    # Strict verified-safe false-positive rate: flagging Trustworthy answers as unreliable
    trustworthy_cases = [r for r in records if r["expected_verdict"] == "Trustworthy"]
    tw_flagged = sum(
        1 for r in trustworthy_cases if r["predicted_verdict"] != "Trustworthy"
    )
    trustworthy_fpr = (
        round(tw_flagged / len(trustworthy_cases), 4) if trustworthy_cases else 0.0
    )

    # Contradiction detection accuracy
    c_true = [1 if r["expected_contradiction"] else 0 for r in records]
    c_pred = [1 if r["predicted_contradictions_count"] > 0 else 0 for r in records]
    c_acc = accuracy_score(c_true, c_pred)
    c_prec = precision_score(c_true, c_pred, zero_division=0)
    c_rec = recall_score(c_true, c_pred, zero_division=0)
    c_f1 = f1_score(c_true, c_pred, zero_division=0)

    # Calibration check on cases with non-null risk score
    risk_pairs = [
        (1 if r["expected_hallucinated"] else 0, r["hallucination_risk"])
        for r in records
        if r["hallucination_risk"] is not None
    ]
    calibration = compute_brier_and_ece(
        [p[0] for p in risk_pairs],
        [p[1] for p in risk_pairs],
    )

    # Latency statistics
    latencies = np.array([float(r["processing_time_ms"]) for r in records], dtype=np.float64)
    within_budget = int(np.sum(latencies <= 10000.0))

    # Error analysis
    false_positives = [
        {
            "id": r["id"],
            "category": r["category"],
            "expected": r["expected_verdict"],
            "predicted": r["predicted_verdict"],
            "reliability_score": r["reliability_score"],
            "reason": r["overall_explanation"],
        }
        for r, yt, yp in zip(records, y_bin_true, y_bin_pred)
        if yt == 0 and yp == 1
    ]
    false_negatives = [
        {
            "id": r["id"],
            "category": r["category"],
            "expected": r["expected_verdict"],
            "predicted": r["predicted_verdict"],
            "reliability_score": r["reliability_score"],
            "reason": r["overall_explanation"],
        }
        for r, yt, yp in zip(records, y_bin_true, y_bin_pred)
        if yt == 1 and yp == 0
    ]

    return {
        "dataset_size": len(records),
        "labels": labels,
        "overall_accuracy": round(float(acc), 4),
        "macro_f1": round(float(macro_f1), 4),
        "confusion_matrix": cm,
        "classification_report": {
            k: (
                {mk: round(float(mv), 4) if isinstance(mv, (int, float)) else mv for mk, mv in v.items()}
                if isinstance(v, dict)
                else round(float(v), 4)
            )
            for k, v in cls_report.items()
        },
        "hallucination_detection": {
            "precision": round(float(h_prec), 4),
            "recall": round(float(h_rec), 4),
            "f1_score": round(float(h_f1), 4),
            "false_positive_rate": round(fpr, 4),
            "false_negative_rate": round(fnr, 4),
            "trustworthy_flagged_rate": trustworthy_fpr,
            "tp": int(tp),
            "fp": int(fp),
            "tn": int(tn),
            "fn": int(fn),
        },
        "contradiction_detection": {
            "accuracy": round(float(c_acc), 4),
            "precision": round(float(c_prec), 4),
            "recall": round(float(c_rec), 4),
            "f1_score": round(float(c_f1), 4),
        },
        "calibration": calibration,
        "latency_ms": {
            "mean": round(float(np.mean(latencies)), 2),
            "median_p50": round(float(np.percentile(latencies, 50)), 2),
            "p95": round(float(np.percentile(latencies, 95)), 2),
            "min": round(float(np.min(latencies)), 2),
            "max": round(float(np.max(latencies)), 2),
            "within_10s_budget_count": within_budget,
            "within_10s_budget_rate": round(within_budget / len(records), 4),
        },
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }
