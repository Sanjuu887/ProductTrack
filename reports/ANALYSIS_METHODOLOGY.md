# ProductTrack – Analysis & Engineering Methodology

## 1. End-to-End Architecture

```mermaid
flowchart LR
    A[Vectorized Data Generator<br/>src/data/generator.py] --> B[Raw Parquet Tables<br/>100K users / 1.46M events]
    B --> C[Data Quality Gate<br/>src/data/quality.py]
    C --> D[DuckDB SQL Engine<br/>stg_*.sql -> mart_*.sql]
    D --> E[Processed Marts<br/>data/processed/]
    E --> F[Python & Stats Modules<br/>src/analysis/ & src/statistics/]
    B --> G[ML Churn & Segmentation<br/>src/machine_learning/]
    G --> E
    E --> H[8-Page Streamlit Dashboard<br/>app/Home.py & app/pages/]
```

---

## 2. Onboarding Funnel & Activation Methodology

- **Strict Sequential Funnel:** Progression across the 7 onboarding stages (`signup → email_verified → first_login → workspace_created → invite_sent → first_project → first_core_feature`) enforces strict timestamp monotonicity (`event_ts_k >= event_ts_{k-1}`). Paid conversion in the strict funnel requires completing through `first_project` plus a non-null `paid_start_date` (`10,779` users, `10.8%`), whereas total paid subscriptions across all accounts (`12,093` users, `12.1%`) includes `1,314` users who converted after `first_project` without firing `first_core_feature`.
- **Product Activation:** Defined as completing `workspace_created`. Overall activation rate is `61.0%` (`61,029` users), with a median Time to Activate of `~27.8 hours`.

---

## 3. Product Engagement Methodology

- **DAU / WAU / MAU:** Computed on a complete 547-day calendar spine (`2024-01-01` to `2025-06-30`) using distinct active `user_id`s over 1-day, trailing 7-day, and trailing 30-day rolling windows.
- **Stickiness:** `DAU / MAU` (`6.2%` trailing 30-day average; `2.04` events/DAU; `1.12` sessions/DAU).
- **Sessionization:** `799,830` distinct sessions across `1,459,403` events (`~1.82` events/session).

---

## 4. Right-Censored Retention Methodology

To prevent immature cohorts (e.g., late June 2025 signups) from being misclassified as churned/inactive:
- **D1 / D7 / D30 Retention:** A user is included in the denominator for Day $N$ **only if** `signup_date + N days <= max_event_date` (`2025-06-30`).
  - **D1** (exact day 1): `43.1%` (`n = 99,772`)
  - **D7** (days 6–8 window): `25.4%` (`n = 98,412`)
  - **D30** (days 28–32 window): `17.4%` (`n = 93,213`)
- **Weekly Cohort Matrix (W0–W12):** A cohort-week cell `(cohort_week, w)` is retained **only if** `cohort_week + (w * 7 + 6) days <= max_event_date`. Unobserved future cells remain `NULL`/`NaN`.

---

## 5. Subscription, MRR Waterfall & Churn Separation

- **Historical MRR Ledger:** Computed via an $O(N \log N)$ event-delta ledger (`+initial_mrr` on `paid_start_date`, `plan_mrr - initial_mrr` on `plan_change_date`, `-plan_mrr` on `cancel_date`) summed via SQL window functions. This avoids the reference repository's `mrr = 0` historical overwrite bug and $O(D \times N)$ cross-join bottleneck.
- **Contractual vs. Behavioral Churn:** Contractual churn tracks explicit subscription cancellations (`1,734` users, `14.3%` of `12,093` paid accounts), while behavioral inactivity monitors currently active paying accounts with `>= 30` days since their last event (`2,317` accounts).

---

## 6. Statistical Experimentation (`onboarding_v2`)

- **Clean Randomization:** Assignment (`n = 23,002`: `11,543` control, `11,459` treatment) occurs `1–14` minutes post-signup, strictly prior to `workspace_created` (`0` contaminated users).
- **Guardrails:** Chi-square Sample Ratio Mismatch test (`p = 0.5797`, healthy 50/50 split), two-proportion z-test (`α = 0.05`), Wilson 95% CIs per arm, Wald 95% CI on lift, and post-hoc statistical power.

---

## 7. Time-Aware Churn ML & Customer Segmentation

- **Zero-Leakage Windowing:** Features are aggregated strictly within `[obs_end - 30d, obs_end]` where `obs_end = paid_start_date + 30d`. The target is cancellation in `(paid_start_date + 30d, paid_start_date + 120d]` among accounts still active at `obs_end` (`n = 8,743` eligible; earliest 75% `n = 6,557` train, latest 25% `n = 2,186` out-of-time test).
- **RFM K-Means Clustering:** Standardizes `[log1p(recency_days), log1p(active_days), log1p(total_sessions), distinct_features, log1p(plan_mrr)]` across all `100,000` users. `k = 4` (`silhouette = 0.4192`, strong elbow inflection from `k=2` to `k=4`) cleanly separates `Power Paid Champions`, `Engaged Free/Trial Evaluators`, `Recent New / Early Evaluators`, and `Dormant / Inactive Accounts`.
