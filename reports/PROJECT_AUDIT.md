# ProductTrack – Reference Repository Audit (`PROJECT_AUDIT.md`)

**Reference Repository:** `https://github.com/supreetha9/saas-growth-analytics`  
**Original License:** MIT License — Copyright (c) 2026 Supreetha Gurrala (`Vijaya Supreetha Gurrala` in `pyproject.toml`)  
**Audit Date:** 2026-12-17  
**Target Project:** ProductTrack – SaaS Product & Growth Analytics

---

## 1. Executive Audit Summary

The reference repository provides a clean, well-organized foundation for B2B SaaS product analytics using DuckDB, pandas, statsmodels, scikit-learn, Plotly, and Streamlit. However, a line-by-line code, SQL, statistical, and UI audit uncovered **critical analytical bugs, data-generation inconsistencies, broken dashboard interactivity, severe runtime bottlenecks, and missing portfolio modules**.

### Headline Findings
1. **Unvectorized Data Generator Timeout:** `python/src/generate_data.py` uses `DataFrame.iterrows()`, per-event `uuid.uuid4()`, and repeated `DataFrame.loc` lookups inside nested Python loops across 100,000 users (~1.45M events). In local testing, `fact_events.parquet` had not completed after >3 minutes.
2. **Broken Funnel Filter in Streamlit (`02_funnel.py`):** Changing the `Acquisition Channel` selectbox passes `[selected, None]` to `analyze_funnel()`, which always selects the `acquisition_channel IS NULL` rollup row—meaning **all channel selections rendered the global total**.
3. **Incorrect KPI Denominators (`mart_product_growth_daily.sql`):**
   - `activation_rate` divides day-`t` activations by day-`t` signups (same-day mismatch; can exceed 100%).
   - `trial_to_paid_rate` divides day-`t` `new_paid` by day-`t` `new_signups` instead of eligible trial/cohort signups.
   - `churn_rate` divides day-`t` `churned_users` by day-`t` `new_signups` instead of active paying customers.
   - `cumulative_mrr` performs an $O(\text{days} \times \text{users})$ `CROSS JOIN` (~54.6M pairs) and undercounts historical MRR because cancelled subscriptions overwrite `mrr = 0` in `generate_data.py`.
4. **Experiment Contamination (`generate_data.py` & `mart_experiment_results.sql`):** `assigned_ts` is `signup_date + 1..48h`, while baseline `workspace_created` occurs at `signup_date + 1..72h`. Users who already created a workspace *before* `assigned_ts` are counted as non-activated under `e.event_ts >= ex.assigned_ts`, and treatment lift timestamps (`2..48h`) can also precede `assigned_ts`.
5. **Disconnected Churn & Unsubstantiated Executive Claims:** In `generate_data.py`, `cancel_date` is an independent Bernoulli coin flip (15%–18%), and `extra` events are uniformly distributed over `[0, 180)` days regardless of `cancel_date` or `acquisition_channel`. Consequently, claims in `docs/executive_summary.rst` that *"Referral converts at the highest rate"* and *"Churn correlates with recency and engagement depth"* are not backed by the data-generating process.
6. **ML Data Leakage & Missing Evaluation (`analysis.py`):** `score_churn_risk()` trains and evaluates `LogisticRegression` on 100% of labeled data without a train/test split, time-aware cutoffs, evaluation metrics (ROC-AUC, precision, recall, F1, confusion matrix), or leakage prevention.

---

## 2. Component-by-Component Audit

| # | Area | Status | What Works | Limitations, Bugs & Gaps | Proposed Action |
|---|---|---|---|---|---|
| 1 | **Folder Structure** | Partial | Clear separation of `sql/`, `python/src/`, `streamlit_app/`, `tests/`, `docs/` | Uses `python/src/` instead of standard `src/`; missing `notebooks/`, `reports/`, `scripts/`, `.streamlit/config.toml`, `requirements.txt` | Reorganize cleanly into `src/`, `app/`, `sql/`, `data/`, `notebooks/`, `reports/`, `tests/`, `scripts/` |
| 2 | **License & Attribution** | Valid | MIT `LICENSE` present (`Copyright (c) 2026 Supreetha Gurrala`) | Need explicit attribution notice in `README.md` and `LICENSE` for derivative ProductTrack work | Preserve original MIT copyright and add ProductTrack attribution |
| 3 | **Data Generation** (`generate_data.py`) | Defective / Slow | Deterministic seed, realistic table grain (`dim_users`, `fact_events`, `fact_subscriptions`, `fact_experiments`) | >3 min unvectorized loops; `mrr=0` wipes historical MRR; experiment pre-assignment leakage; no channel/segment signal; churn unlinked to engagement; missing onboarding stages (`email_verified`, `first_login`, `first_core_feature`) & multi-event sessions | Vectorize with NumPy (<5s); preserve `plan_mrr` vs `active_mrr`; realistic channel/segment rates, sessionized events, behavioral churn signal, clean experiment assignment at signup |
| 4 | **Data Cleaning & Quality** | Missing | Basic `WHERE user_id IS NOT NULL` in `stg_*.sql` | No Python data quality validator, no duplicate/null/orphan/timestamp-order/outlier checks, no `DATA_QUALITY_REPORT.md` | Build `src/data/quality.py` and generate `reports/DATA_QUALITY_REPORT.md` |
| 5 | **SQL Staging & Marts** | Partial / Buggy | Clean DuckDB views in `sql/staging/`; `ROLLUP` in `mart_funnel.sql` | Denominator bugs in `mart_product_growth_daily.sql`; `CROSS JOIN` MRR; cohort retention lacks observation-window censoring; missing domain SQL folders | Keep & fix DuckDB pipeline; add organized `sql/<domain>/` queries with business question, metric definition, and validated results |
| 6 | **Funnel & Activation** | Partial | Basic 5-step rollup in `mart_funnel.sql` + `analyze_funnel()` | Non-strict sequence check (ignores timestamp order); missing `email_verified`, `first_login`, `first_core_feature`; no time-to-activation; no segment/cohort breakdown | Implement strict sequential + time-to-activation + channel/segment/cohort activation module |
| 7 | **Engagement Analytics** | Missing | Raw events have `event_name`, `device`, `session_id` | No DAU, WAU, MAU, DAU/MAU stickiness, events/user, sessions/user, or feature adoption | Build full engagement module and SQL queries |
| 8 | **Retention & Cohorts** | Partial | Weekly cohort matrix in `mart_cohort_retention.sql` | Incomplete observation windows near dataset end look like 0% retention; missing D1, D7, D30, monthly retention, and segment comparison | Add D1/D7/D30, weekly & monthly cohorts with proper right-censoring of immature cohorts |
| 9 | **Subscription & Revenue** | Incomplete | Tracks `trial_start_date`, `paid_start_date`, `cancel_date`, `mrr` | No ARPU, LTV/plan distribution, upgrade/downgrade tracking, channel/engagement conversion | Add plan tier events/transitions (upgrade/downgrade), preserve historical MRR, compute ARPU & conversion |
| 10 | **Churn Analysis & ML** | Defective | `score_churn_risk()` runs `LogisticRegression` | No train/test split, no time-aware cutoff, future-event leakage, no evaluation metrics, no baseline/Random Forest, no RFM/K-Means segmentation | Build time-aware feature engineering (cutoff before outcome), train/test split, Baseline + LogReg + RandomForest, ROC-AUC/PR/F1/CM, and justified K-Means segmentation |
| 11 | **A/B Testing** | Partial | Two-proportion z-test via `statsmodels` in `analysis.py` | Experiment generator leaks pre-assignment events; missing SRM check, CIs on lift, power analysis, and secondary metrics | Fix assignment timing at `signup_ts`, add SRM chi-square check, 95% CI on lift, secondary metric checks |
| 12 | **Streamlit Dashboard** | Incomplete / Buggy | Clean multipage layout, Plotly charts, `@st.cache_data` | Only 4 pages (need 8); broken channel filter on Funnel page; no theme config; no disclaimer; loads raw 1.4M events inside `score_churn_risk()` on Executive Summary page | Build 8-page SaaS analytics app (`app/Home.py` + `app/pages/01..08`), precompute ML/analytics marts for fast UI, add theme & working filters |
| 13 | **Tests & QA** | Partial | 47 unit tests pass (`test_analysis.py`, `test_generate_data.py`, `test_metrics.py`) | 11 SQL tests skipped without raw data; no tests for churn ML, data quality, edge cases, engagement, D1/D7/D30, or dashboard loaders | Add comprehensive unit + integration tests across all modules and validate end-to-end |
| 14 | **Deployment & Portability** | Not Ready | Relative `Path(__file__)` roots | `Makefile` depends on Unix `pyenv`; `pyproject.toml` only, no `requirements.txt`; 1.4M-event Parquet size needs check for Streamlit Community Cloud | Add `requirements.txt`, `.streamlit/config.toml`, cross-platform `scripts/`, deployment-ready precomputed marts + sample/full mode |

---

## 3. Baseline Verification Results

Executed against the freshly cloned reference repository in `.venv` (Python 3.13.5):
- `pytest -q` (before data generation): **47 passed, 11 skipped** (`tests/test_sql_pipeline.py` skipped because `data/raw/fact_events.parquet` did not exist).
- `python -m python.src.generate_data`: Completed `dim_users` (100,000 rows, 889 KB) and stalled >3 minutes in `_simulate_funnel()` due to unvectorized Python row iteration (`iterrows()` + 1.45M `uuid4()` + `rng.choice()` calls).

---

## 4. Target ProductTrack Architecture Plan

1. **Data Layer (`src/data/`):**
   - Vectorized `generator.py` producing ~100,000 users and ~1.4M–1.6M realistic sessionized events (`signup`, `email_verified`, `first_login`, `workspace_created`, `invite_sent`, `first_project`, `first_core_feature`, plus ongoing feature usage: `dashboard_viewed`, `report_exported`, `automation_run`, `integration_connected`, `settings_changed`, `page_view`).
   - Realistic segment/channel propensity differences, clean `onboarding_v2` randomization at signup, plan transitions (including upgrades/downgrades), non-destructive historical MRR (`gross_mrr` + `subscription_status`), and behavioral engagement decay prior to cancellation.
   - `quality.py` running 12 automated validation checks and generating `reports/DATA_QUALITY_REPORT.md`.
2. **SQL Layer (`sql/`):**
   - `sql/staging/` + `sql/marts/` executed by `src/data/run_sql_models.py` into DuckDB and exported to `data/processed/`.
   - Domain query library under `sql/{activation,engagement,retention,conversion,revenue,churn,experiments,customer_segmentation}/`, each documented with business question, metric definition, SQL, and validated output.
3. **Analytics, Statistics & ML (`src/analysis/`, `src/statistics/`, `src/machine_learning/`):**
   - Strict sequential activation funnel + time-to-activation.
   - DAU/WAU/MAU, stickiness, sessions/user, feature adoption.
   - Right-censored D1/D7/D30, weekly & monthly cohort retention.
   - Conversion, MRR, ARPU, plan upgrades/downgrades.
   - Experiment analyzer (SRM check, two-proportion z-test, Newcombe/Wald 95% CI, statistical power, secondary metrics).
   - Time-aware Churn Prediction (Baseline Dummy, Logistic Regression, Random Forest with leakage-free 30-day observation window, ROC-AUC, Precision, Recall, F1, Confusion Matrix, Feature Importance) + RFM/Behavioral K-Means Segmentation (elbow/silhouette justified).
4. **Dashboard (`app/Home.py` & `app/pages/01..08`):**
   - 8 complete, fast, cached interactive pages backed by precomputed processed Parquet marts (<50 MB total, deployment-friendly for Streamlit Community Cloud!).
