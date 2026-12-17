# ProductTrack – Data Dictionary

> **Synthetic Data Notice:** All tables are deterministically generated synthetic B2B SaaS datasets (`SEED = 42`, `2024-01-01` to `2025-06-30`).

---

## 1. Raw Tables (`data/raw/`)

### `dim_users.parquet` (100,000 rows, 1 row per user)
| Column | Type | Nullable | Description |
|---|---|---|---|
| `user_id` | string | No | Primary key (`u_000000` – `u_099999`) |
| `signup_date` | datetime64 | No | Registration date (`2024-01-01` to `2025-06-30`) |
| `company_size` | string | No | `startup`, `smb`, `mid-market`, `enterprise` |
| `industry` | string | No | One of 8 B2B industries (`Technology`, `Healthcare`, `Finance`, `Education`, `Retail`, `Manufacturing`, `Media`, `Professional Services`) |
| `acquisition_channel` | string | No | `organic`, `paid_search`, `referral`, `partner` |
| `signup_plan` | string | No | Initial plan selected at registration (`free` or `trial`) |
| `country` | string | No | ISO-like country group (`US`, `UK`, `CA`, `DE`, `IN`, `AU`, `FR`, `Other`) |

### `fact_events.parquet` (1,459,403 rows, 1 row per product event)
| Column | Type | Nullable | Description |
|---|---|---|---|
| `event_id` | string | No | Primary key (`e_00000000` – `e_01459402`) |
| `user_id` | string | No | Foreign key to `dim_users.user_id` |
| `event_name` | string | No | Onboarding stages (`signup`, `email_verified`, `first_login`, `workspace_created`, `invite_sent`, `first_project`, `first_core_feature`) or ongoing engagement features (`dashboard_viewed`, `feature_used`, `report_exported`, `automation_run`, `integration_connected`, `settings_changed`, `page_view`) |
| `event_ts` | datetime64 | No | Event timestamp (`>= signup_date`, `<= 2025-06-30 23:59:59`, `<= cancel_date`) |
| `device` | string | No | `desktop`, `mobile`, or `tablet` |
| `session_id` | string | No | Session identifier grouping 1–4 events within a visit |

### `fact_subscriptions.parquet` (100,000 rows, 1:1 with `dim_users`)
| Column | Type | Nullable | Description |
|---|---|---|---|
| `user_id` | string | No | Primary & foreign key to `dim_users.user_id` |
| `trial_start_date` | datetime64 | Yes | Date trial started (populated when `signup_plan = 'trial'`) |
| `paid_start_date` | datetime64 | Yes | Date of paid conversion (null if never converted) |
| `cancel_date` | datetime64 | Yes | Date of subscription cancellation (null if active or unpaid) |
| `plan_tier` | string | No | Latest plan tier (`free`, `trial`, `pro`, `enterprise`) |
| `initial_paid_tier` | string | Yes | Initial paid tier at conversion (`pro` or `enterprise`; null if unpaid) |
| `plan_change_type` | string | Yes | `upgrade` or `downgrade` if plan changed post-conversion |
| `plan_change_date` | datetime64 | Yes | Effective date of upgrade or downgrade |
| `plan_mrr` | float64 | No | Tier MRR (`$0` free/trial, `$29` pro, `$199` enterprise) preserved even after cancel for historical MRR accounting |
| `active_mrr` | float64 | No | Currently active MRR (`plan_mrr` if paid and not cancelled, else `0.0`) |
| `mrr` | float64 | No | Alias of `active_mrr` for backward compatibility |

### `fact_experiments.parquet` (23,002 rows)
| Column | Type | Nullable | Description |
|---|---|---|---|
| `user_id` | string | No | Foreign key to `dim_users.user_id` |
| `experiment_name` | string | No | Experiment identifier (`onboarding_v2`) |
| `variant` | string | No | Randomized 50/50 assignment (`control` or `treatment`) |
| `assigned_ts` | datetime64 | No | Assignment timestamp (1–14 minutes post-signup, strictly prior to `workspace_created`) |

---

## 2. Processed Analytical Marts (`data/processed/` & `data/deploy/`)

| Mart | Grain | Purpose |
|---|---|---|
| `mart_funnel` | Segment type × segment value | Strict sequential 7-stage onboarding + paid conversion counts & time-to-activation |
| `mart_cohort_retention` | Cohort week × weeks since signup (0–12) | Right-censored weekly cohort retention matrix |
| `mart_d1_d7_d30_retention` | Signup month | Strictly right-censored Day 1, Day 7, and Day 30 retention rates |
| `mart_engagement_daily` | Calendar day (`547` days) | DAU, 7-day WAU, 30-day MAU, stickiness (`DAU/MAU`), events & sessions per DAU |
| `mart_feature_adoption` | Feature × plan tier | Adoption rates and usage depth across 7 core product features |
| `mart_product_growth_daily` | Calendar day (`547` days) | Daily signups, cohort 7d activation rate, new paid, churned users, active paying users, daily churn rate, running MRR |
| `mart_experiment_results` | Experiment × channel × variant | Control vs treatment primary & secondary experiment outcomes |
| `mart_revenue_monthly` | Calendar month (`18` months) | Monthly MRR waterfall (New, Expansion, Contraction, Churned, Ending MRR) and ARPU |
| `mart_churn_scores` | Active paying user (`10,359` rows) | Out-of-time ML churn probability, risk tier (`low`/`medium`/`high`), and behavioral features |
| `mart_churn_model_metrics` | Model (`3` rows) | Out-of-time evaluation for Baseline, Logistic Regression, and Random Forest |
| `mart_churn_feature_importance` | Feature (`19` rows) | Random Forest Gini importances & Logistic Regression coefficients |
| `mart_customer_segments` | Cluster (`4` rows) | K-Means RFM & behavioral segment profiles |
| `mart_segmentation_k_eval` | Cluster count `k=2..6` | Inertia & silhouette score justification |
| `mart_segmentation_by_size` | Segment × company size | User distribution across segments and company sizes |
