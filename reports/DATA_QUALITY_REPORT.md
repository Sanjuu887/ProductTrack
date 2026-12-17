# ProductTrack – Data Quality Report

> **Synthetic Data Notice:** All tables analyzed in ProductTrack are deterministically generated synthetic B2B SaaS datasets (`SEED = 42`) designed to model realistic product behavior without exposing proprietary customer data.

## 1. Validation Summary

- **Checks Executed:** 11
- **Passed:** 11
- **Warnings:** 0
- **Failed:** 0
- **Overall Data Status:** HEALTHY

## 2. Dataset Inventory & Temporal Coverage

| Table | Rows | Coverage / Notes |
|---|---:|---|
| `dim_users` | 100,000 | Signups from `2024-01-01` to `2025-06-30` |
| `fact_events` | 1,459,403 | Events from `2024-01-01 00:01:25` to `2025-06-30 23:59:59` |
| `fact_subscriptions` | 100,000 | 1:1 with `dim_users`; tracks trial, paid, upgrades/downgrades, churn, MRR |
| `fact_experiments` | 23,002 | `onboarding_v2` randomized A/B test assignments |

## 3. Automated Data Quality Checks

| ID | Category | Check | Status | Measured Value | Notes |
|---|---|---|---|---|---|
| `DQ-01` | Schema & Types | All required columns present with expected timestamp/numeric dtypes | **PASS** | `missing_cols=0, dtypes_ok=True` | Missing columns by table: {'dim_users': [], 'fact_events': [], 'fact_subscriptions': [], 'fact_experiments': []} |
| `DQ-02` | Completeness | Zero unexpected nulls in mandatory/non-nullable columns | **PASS** | `0 violations` | Nullable date/change fields (trial_start_date, paid_start_date, cancel_date, plan_change_*) are structurally optional. |
| `DQ-03` | Uniqueness & Duplicates | Unique primary keys (user_id, event_id) and unique experiment assignments | **PASS** | `dups(users=0, events=0, subs=0, exps=0)` | Checked primary keys and (user_id, experiment_name) composite uniqueness. |
| `DQ-04` | Domain Validity | All categorical & event_name values belong to approved enumerations | **PASS** | `0 invalid values` | Approved event types (14): ['automation_run', 'dashboard_viewed', 'email_verified', 'feature_used', 'first_core_feature', 'first_login', 'first_project', 'integration_connected', 'invite_sent', 'page_view', 'report_exported', 'settings_changed', 'signup', 'workspace_created'] |
| `DQ-05` | Referential Integrity | All fact foreign keys resolve to dim_users with 1:1 user-subscription coverage | **PASS** | `orphans(ev=0, sub=0, exp=0), missing_sub=0` | dim_users=100,000, fact_subscriptions=100,000 |
| `DQ-06` | Temporal Integrity | Signups within 2024-01-01..2025-06-30; events >= signup_date, <= end_date, <= cancel_date | **PASS** | `errors=0` | signup_oor=0, ev_before_signup=0, ev_after_end=0, post_cancel=0 |
| `DQ-07` | Funnel Sequence | Strict sequential ordering across all 7 onboarding stages (no stage skipping or inverted timestamps) | **PASS** | `0 violations` | Verified stage_i timestamp >= stage_{i-1} timestamp for all users. |
| `DQ-08` | Experiment Integrity | Experiment assigned_ts precedes workspace_created outcome (zero pre-assignment leakage) | **PASS** | `0 contaminated users` | Checked 14,402 activated experiment participants. |
| `DQ-09` | Subscription Consistency | Paid dates >= signup, cancel > paid, plan_mrr matches tier, active_mrr consistent with status | **PASS** | `0 errors` | paid<signup=0, cancel<=paid=0, mrr_mismatch=0, active_mrr_bad=0 |
| `DQ-10` | User-Event Coverage | 100% of registered users have a corresponding signup event | **PASS** | `100,000 / 100,000` | Missing signup event for 0 users. |
| `DQ-11` | Outlier Investigation | Events-per-user distribution within realistic B2B SaaS bounds (no synthetic runaway bots) | **PASS** | `median=11, mean=14.6, p99=56, max=86` | min=1, p99.9=69, extreme IQR (>3x) users=194 |

## 4. Missing-Value Analysis

| Table | Column | Null Count | Null % | Expected Nullable? |
|---|---|---:|---:|---|
| `dim_users` | `user_id` | 0 | 0.0% | No |
| `dim_users` | `signup_date` | 0 | 0.0% | No |
| `dim_users` | `company_size` | 0 | 0.0% | No |
| `dim_users` | `industry` | 0 | 0.0% | No |
| `dim_users` | `acquisition_channel` | 0 | 0.0% | No |
| `dim_users` | `signup_plan` | 0 | 0.0% | No |
| `dim_users` | `country` | 0 | 0.0% | No |
| `fact_subscriptions` | `trial_start_date` | 45,258 | 45.3% | Yes (structural) |
| `fact_subscriptions` | `paid_start_date` | 87,907 | 87.9% | Yes (structural) |
| `fact_subscriptions` | `cancel_date` | 98,266 | 98.3% | Yes (structural) |
| `fact_subscriptions` | `initial_paid_tier` | 87,907 | 87.9% | Yes (structural) |
| `fact_subscriptions` | `plan_change_type` | 99,033 | 99.0% | Yes (structural) |
| `fact_subscriptions` | `plan_change_date` | 99,033 | 99.0% | Yes (structural) |

## 5. Outlier Investigation (Events per User)

| Statistic | Value |
|---|---:|
| Min events / user | 1 |
| Median events / user | 11.0 |
| Mean events / user | 14.59 |
| 95th percentile | 42.0 |
| 99th percentile | 56.0 |
| 99.9th percentile | 69.0 |
| Max events / user | 86 |

No synthetic runaway accounts or corrupt negative durations exist; long-tail power users reflect multi-session retained enterprise/pro accounts.
