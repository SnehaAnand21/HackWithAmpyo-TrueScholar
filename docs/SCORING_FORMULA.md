# TrueScholar Reliability Scoring Formula & Trust Classification Rules

**Modules:** 7 (Reliability Scoring), 8 (Trust Classification), 10 (Hallucination Risk Analysis)  
**Author:** Sneha A (Team Pacers — Easwari Engineering College)

## 1. Reliability Score (0–100) — Transparent Evidence-Based Heuristic

Let $V$ be the number of **verifiable factual claims** extracted from the AI-generated answer (conversational greetings, pure opinions, and assumptions are excluded from $V$).

If $V = 0$ or no source evidence passages were provided (and no fabricated citations appear), the engine returns `reliability_score: null` and classifies the answer as **Unverifiable** rather than inventing a score.

For $V > 0$:

$$
R_{\text{sup}} = \frac{\text{supported}}{V}, \quad
R_{\text{con}} = \frac{\text{contradicted} + \text{fabricated} + 0.55 \cdot \text{misleading}}{V}, \quad
C_{\text{cov}} = \frac{\text{claims with } \ge 1 \text{ relevant passage}}{V}
$$

$$
E_{\text{str}} = \text{mean}(\text{MiniLM similarity of primary evidence for supported claims}), \quad
U_{\text{unc}} = \text{mean}(1 - \text{NLI confidence})
$$

$$
\text{raw} = 0.60 \cdot R_{\text{sup}} + 0.20 \cdot C_{\text{cov}} + 0.20 \cdot E_{\text{str}} - 0.50 \cdot R_{\text{con}} - 0.10 \cdot U_{\text{unc}} - P_{\text{cross}}
$$

where $P_{\text{cross}} = \min(0.10,\; 0.05 \times \text{cross\_source\_conflicts})$.

Boundary anchors:
- Fabricated with 0 supported claims: capped at `14.0 / 100`.
- Contradicted with 0 supported/misleading claims: capped at `28.0 / 100`.
- Neutral / Insufficient-evidence only: anchored in `[10.0, 38.0]` (never rewarded as trustworthy nor penalized as fabricated).

$$
\text{reliability\_score} = \text{clamp}(\text{raw}, 0, 1) \times 100
$$

> **Calibration Notice:** This score is an interpretable evidence-based heuristic, **not** a statistically calibrated probability of factual truth.

## 2. Five Trust Classification Rules (+ Unavailable)

| Trust Verdict | Exact Decision Criteria |
| --- | --- |
| **Verification unavailable** | Local embedding or NLI model failed to load or pipeline errored. |
| **Fabricated** | $\ge 1$ claim triggered strict fabricated rule (invalid/non-existent citation on ungrounded/refuted factual claim, OR extreme numeric conflict with NLI contradiction $\ge 0.85$) AND (`fabricated / V >= 0.5`, OR `supported == 0`, OR `(fabricated + contradicted) / V >= 0.75`). |
| **Misleading** | Direct contradictions/misleading claims undermine the answer: (`contradicted > 0` and `supported == 0`), OR `(contradicted + misleading + fabricated) / V >= 0.5`, OR `(contradicted + fabricated) >= supported`. |
| **Trustworthy** | `supported / V >= 0.75`, zero contradicted/misleading/fabricated claims, zero cross-source conflicts, and `reliability_score >= 65.0`. |
| **Unverifiable** | `V == 0`, OR no source passages supplied, OR insufficient evidence predominates with zero supported/contradicted/fabricated claims. |
| **Partially Reliable** | Mixed supported and unsupported/minor-issue responses not meeting the categories above. |

## 3. Hallucination Risk Index (0.0–1.0)

$$
\text{risk} = \text{clamp}\left(
  0.45 \cdot \min\left(1, \frac{\text{con} + 1.2\cdot\text{fab} + 0.65\cdot\text{mis}}{V}\right)
  + 0.25 \cdot \frac{\text{insufficient}}{V}
  + 0.15 \cdot \text{invalid\_citation\_ratio}
  + 0.15 \cdot U_{\text{unc}},
  0, 1
\right)
$$

Risk bands: `Low` (`< 0.22`), `Moderate` (`0.22–0.44`), `High` (`0.45–0.69`), `Critical` (`>= 0.70`).
