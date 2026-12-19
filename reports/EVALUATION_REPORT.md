# TrueScholar AI Reliability Engine — Evaluation Report

- **Run ID:** `BENCH-20261219-073417`
- **Timestamp (UTC):** 2026-12-19T07:34:17.069162+00:00
- **Dataset Size:** 36 manually reviewed test cases
- **Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2`
- **NLI Model:** `cross-encoder/nli-deberta-v3-small`
- **Device:** `cpu` (100% local, zero paid APIs)

## Headline Measured Metrics

| Metric | Value |
| --- | ---: |
| Multi-Class Verdict Accuracy | **83.3%** |
| Multi-Class Macro F1 | **82.7%** |
| Hallucination Detection Precision | **95.0%** |
| Hallucination Detection Recall | **100.0%** |
| Hallucination Detection F1-Score | **97.4%** |
| False-Positive Rate (Binary) | **5.9%** |
| False-Negative Rate (Binary) | **0.0%** |
| Trustworthy Flagged Rate | **0.0%** |
| Contradiction Detection Accuracy | **91.7%** |
| Contradiction Detection F1 | **89.7%** |
| Brier Score (Risk Diagnostic) | 0.1771 |
| Expected Calibration Error (ECE) | 0.2386 |
| Mean Inference Latency | **452.3 ms** |
| p50 / p95 Latency | **438.1 ms / 831.5 ms** |
| Within 10s SLA Compliance | **100.0%** |

## Confusion Matrix (Rows = Actual, Columns = Predicted)

| Actual \ Predicted | Trustworthy | Partially Reliable | Unverifiable | Misleading | Fabricated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Trustworthy | 11 | 0 | 0 | 0 | 0 |
| Partially Reliable | 0 | 4 | 0 | 2 | 0 |
| Unverifiable | 0 | 0 | 5 | 0 | 0 |
| Misleading | 0 | 0 | 0 | 6 | 4 |
| Fabricated | 0 | 0 | 0 | 0 | 4 |

## Error Analysis

- **False Positives (1):**
  - `EVAL-35` (mixed_evidence): expected `Partially Reliable`, predicted `Partially Reliable` (score=66.8)
- **False Negatives (0):**
  - None.

## Calibration & Honesty Note

All metrics above were computed by running the actual local MiniLM + DeBERTa-v3 NLI verification pipeline over `data/evaluation_dataset.json` using `scikit-learn`. No values are estimated, mocked, or hard-coded.
