# Phase 1: Label semantics and literature review

**Dataset audited:** PhysioNet/Computing in Cardiology Challenge 2019, version 1.0.0  
**Local source:** `/Users/pavanvanish/SepsisPulse/dataset/raw/challenge-2019-1.0.0/training`  
**Local audit output:** [`dataset_audit.json`](dataset_audit.json)  
**Audit implementation:** [`audit_physionet.py`](../src/data/audit_physionet.py)

## Verified task and label definition

The Challenge asks for a risk score and binary prediction at every hour, using only measurements available up to and including that hour. In the training files, a septic patient's `SepsisLabel` is 1 from `t_sepsis - 6 hours` onward; it remains 1 after onset. Therefore the first positive label identifies the beginning of the six-hour pre-onset window, not the clinical onset timestamp. The label is not itself a clean indicator that onset will occur within the next six hours: after the onset time it continues to be positive.

The challenge defines onset retrospectively from suspected infection and organ dysfunction criteria approximating Sepsis-3: suspicion is based on the temporal relationship between blood cultures and IV antibiotics, while organ dysfunction uses a two-point SOFA deterioration. Label construction also includes antibiotic-duration conditions described in the official specification. The released hourly label does not supply a separate exact onset column.

### Two evaluation tracks

1. **Track A — Challenge reproduction:** predict the supplied hourly `SepsisLabel` from the current and past observations, and calculate the official normalized utility score with the challenge's prediction rule and utility implementation. Do not shift the labels an additional six hours. This reproduces the benchmark convention, including post-onset positive hours.
2. **Track B — Strict early-warning framing:** define the target explicitly as an event occurring in a future horizon, e.g. onset within `(t, t+6h]`, while excluding post-onset observations. The hourly label alone does not recover exact onset: if the first positive label occurs at hour `k`, the documented onset is nominally `k+6`, subject to hourly discretization and endpoint conventions. This is a derived onset estimate, not an independently observed timestamp. Any event-target results must state this assumption and use only records at or before prediction time.

The separate PhysioNet utility metric rewards a septic patient's positive predictions most near six hours before onset, gives a reward over a bounded early window, penalizes very early, late, and missed predictions, and penalizes false alarms in non-septic patients. It is a temporally structured utility score, not ordinary row-level accuracy. The official scoring code should be used for Track A; a custom alert policy and event-level metrics should be stated for Track B.

## Literature and methodological implications

- The Challenge paper formalizes a prospective hourly prediction setup, use of current and past data only, the Sepsis-3-inspired onset construction, and the clinical utility metric. It motivates evaluating timeliness and false alarms alongside discrimination.
- The Challenge drew data from three geographically distinct hospital systems, with differences in EHR systems and practice patterns. The public training cohorts should be analyzed separately, and cross-cohort validation is useful, but it is not a substitute for external validation at the held-out third hospital.
- Later interpretability work on this benchmark demonstrates global explanations for deep models, but explanations describe fitted model associations; they do not establish clinical causality or validate deployment safety.
- These retrospective records have substantial measurement sparsity and cohort-specific missingness. Missingness can encode monitoring and care processes as well as physiology. Imputation, feature selection, scaling, and threshold selection must be fit on training patients only, and missingness indicators should be considered explicitly.

## Audit findings to carry forward

The local scan found 20,336 Set A patients (790,215 rows) and 20,000 Set B patients (761,995 rows), with 41 common columns and no detected empty files, schema mismatches, row-width errors, nonnumeric fields, or non-increasing/missing `ICULOS`. Positive patients were 1,790 in A and 1,142 in B. Important cohort shifts include `EtCO2` missingness (100.00% A, 92.44% B), `DBP` (48.13% A, 13.94% B), and row-positive prevalence (2.17% A, 1.42% B). These are structural checks, not clinical validity checks; plausible ranges, duplicated records, and label onset consistency were not exhaustively clinically adjudicated.

## References

1. Reyna MA, Josef C, Seyedi S, et al. **Early Prediction of Sepsis from Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019.** *Critical Care Medicine*. 2020;48(2):210–217. [Article](https://pmc.ncbi.nlm.nih.gov/articles/PMC6964870/) · [official challenge page and specification](https://physionet.org/content/challenge-2019/1.0.0/).
2. Reyna MA, Josef C, Seyedi S, et al. **Early Prediction of Sepsis from Clinical Data: the (PhysioNet/Computing in Cardiology) Challenge.** Challenge manuscript and utility metric description. [PhysioNet manuscript PDF](https://physionet.org/static/published-projects/challenge-2019/1.0.0/physionet_challenge_2019_ccm_manuscript.pdf).
3. Shickel B, Tighe PJ, Bihorac A, Rashidi P. **Exploring a global interpretation mechanism for deep learning networks when predicting sepsis.** 2023. [Article](https://pmc.ncbi.nlm.nih.gov/articles/PMC9945464/).

## Limits and next audit work

The label mechanism is documented in the Challenge specification, but exact event time cannot be independently reconstructed from this released field alone. Before modeling, implement unit-level checks for binary labels and monotonic label sequences, confirm first-positive-index conventions against the official sample/scoring implementation, and obtain/use the official utility code. Add value-range and duplicate-row checks. Literature review here is focused on benchmark semantics and methodological risks; it is not a systematic review.
