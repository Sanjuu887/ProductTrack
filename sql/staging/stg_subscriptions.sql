CREATE OR REPLACE VIEW stg_subscriptions AS
SELECT
    user_id,
    CAST(trial_start_date AS DATE)   AS trial_start_date,
    CAST(paid_start_date AS DATE)    AS paid_start_date,
    CAST(cancel_date AS DATE)        AS cancel_date,
    LOWER(TRIM(plan_tier))           AS plan_tier,
    LOWER(TRIM(initial_paid_tier))   AS initial_paid_tier,
    LOWER(TRIM(plan_change_type))    AS plan_change_type,
    CAST(plan_change_date AS DATE)   AS plan_change_date,
    COALESCE(CAST(plan_mrr AS DOUBLE), 0.0)   AS plan_mrr,
    COALESCE(CAST(active_mrr AS DOUBLE), 0.0) AS active_mrr,
    CASE
        WHEN initial_paid_tier = 'enterprise' THEN 199.0
        WHEN initial_paid_tier = 'pro'        THEN 29.0
        ELSE 0.0
    END AS initial_mrr,
    CASE
        WHEN paid_start_date IS NOT NULL AND cancel_date IS NULL THEN 'active'
        WHEN cancel_date IS NOT NULL                             THEN 'churned'
        WHEN trial_start_date IS NOT NULL                        THEN 'trial'
        ELSE 'free'
    END AS subscription_status
FROM raw_fact_subscriptions
WHERE user_id IS NOT NULL;
