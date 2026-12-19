# SepsisPulse — Phase 6.1: Early-Warning Validity & Warning-Window Audit

## 1. Purpose

Phase 6 reported a `48.0`-hour median lead time at threshold `0.50`, which can be inflated by alerts occurring very early in an ICU stay. This audit separates **clinically relevant warning windows** (`6h`, `12h`, `24h`, `48h` before the challenge-derived onset reference `first_pos_iculos + 6`) from early alerts occurring more than 24 hours before onset.

- **Onset reference limitation:** `first_pos_iculos + 6` is a challenge-derived reference, not an independently verified clinical onset timestamp.
- **Excluded patients:** `76` validation patients and `62` test patients with `SepsisLabel = 1` at `ICULOS = 1` are excluded from pre-onset warning-window evaluation.

---

## 2. First-Alert Timing Distribution (Untouched Test Set, 378 Eligible Patients)

| Threshold | Within 6h | 6–12h | 12–24h | Earlier than 24h | At/After Onset | No Alert |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **0.30** | 9 | 45 | 66 | 253 | 1 | 4 |
| **0.50** | 21 | 43 | 51 | 229 | 12 | 22 |
| **0.70** | 34 | 32 | 34 | 175 | 19 | 84 |

At threshold `0.50`, `229` of `378` eligible positive patients (`60.6%`) received their *first* alert more than 24 hours before estimated onset, which explains the `48.0`-hour median lead time.

---

## 3. Window-Specific Sensitivity (Any Alert Within Window)

| Split / Threshold | Within 6h | Within 12h | Within 24h | Within 48h | Any-Time Patient Sensitivity (all 440) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Val (0.30)** | 0.9093 | 0.9341 | 0.9560 | 0.9725 | 0.9818 |
| **Val (0.50)** | 0.8132 | 0.8434 | 0.8819 | 0.9121 | 0.9159 |
| **Val (0.70)** | 0.5962 | 0.6511 | 0.6868 | 0.7115 | 0.7136 |
| **Test (0.30)** | 0.9497 | 0.9603 | 0.9788 | 0.9841 | 0.9841 |
| **Test (0.50)** | 0.8069 | 0.8439 | 0.8862 | 0.9021 | 0.9250 |
| **Test (0.70)** | 0.5714 | 0.6138 | 0.6667 | 0.7116 | 0.7455 |

---

## 4. False Alarms in Positive Patients (Before 24h Window) vs. Negative Patients

| Test Threshold | Pos Pre-24h FP Episodes | Pos Pre-24h Days | Pos Pre-24h FP / Day | Neg Patient FP Episodes | Neg Patient FP / Day |
| ---: | ---: | ---: | ---: | ---: | ---: |
| **0.30** | 713 | 725.96 | 0.9822 | 10,007 | 1.1605 |
| **0.50** | 817 | 712.04 | 1.1474 | 6,481 | 0.7516 |
| **0.70** | 835 | 674.62 | 1.2377 | 2,681 | 0.3109 |

---

## 5. Verification

- `pytest tests/test_early_warning_evaluation.py -v`: **3 passed in 3.64s** (including `test_evaluate_warning_windows_buckets`).
- No model retraining, no Phase 1–5 modifications, and no test-set threshold tuning were performed.
