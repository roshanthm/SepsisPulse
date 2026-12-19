# SepsisPulse — Methodology

## 1. Dataset
- **Source:** PhysioNet/Computing in Cardiology Challenge 2019 (`40,336` ICU stays, `1,552,210` hourly rows across Training Set A and B).
- **Label Convention:** `SepsisLabel = 1` starting 6 hours prior to clinical sepsis onset (`t >= t_sepsis - 6`) through `t_sepsis + 3`.
- **Estimated Onset Reference:** `first_positive_ICULOS + 6` hours (challenge-derived reference, not an independently verified clinical onset timestamp).

## 2. Feature Engineering (`92` Engineered Features)
- **Core Vitals (`HR`, `O2Sat`, `Temp`, `SBP`, `MAP`, `DBP`, `Resp`):** Previous hour (`_prev1`), 1-hour delta (`_diff1`), causal rolling means (`3h`, `6h`, `12h`), 6h min/max, 6h trend (`value - roll6_mean`), missingness (`_isna`), and hours since last observation (`_hours_since_obs`).
- **Key Labs (`11` labs):** Missingness (`_isna`) and staleness (`_hours_since_obs`) without forward-filling.

## 3. Model & Evaluation
- **Model:** LightGBM binary classifier (`scale_pos_weight = 54.5438` on training split, early stopping on validation `auc`).
- **Evaluation:** Hourly-row metrics (AUROC `0.8180`, AUPRC `0.1037`), patient-level detection, warning-window sensitivity (`6h`, `12h`, `24h`, `48h`), and false-alarm episodes per negative patient-day (with optional 6-hour cooldown).
