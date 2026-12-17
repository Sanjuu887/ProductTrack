CREATE OR REPLACE TABLE mart_product_growth_daily AS
WITH bounds AS (
    SELECT MAX(event_date) AS max_event_date FROM stg_events
),

date_spine AS (
    SELECT UNNEST(GENERATE_SERIES(
        (SELECT MIN(signup_date) FROM stg_users),
        (SELECT MAX(signup_date) FROM stg_users),
        INTERVAL 1 DAY
    ))::DATE AS metric_date
),

daily_signups AS (
    SELECT signup_date AS metric_date, COUNT(*) AS new_signups
    FROM stg_users
    GROUP BY signup_date
),

-- Cohort-aligned 7-day activation (for signups on metric_date who activated within 7 days)
cohort_activations AS (
    SELECT
        u.signup_date AS metric_date,
        COUNT(DISTINCT u.user_id) AS cohort_size,
        COUNT(DISTINCT CASE
            WHEN e.event_date BETWEEN u.signup_date AND u.signup_date + 7
            THEN u.user_id
        END) AS cohort_7d_activated
    FROM stg_users u
    LEFT JOIN stg_events e
        ON u.user_id = e.user_id
        AND e.event_name = 'workspace_created'
    GROUP BY u.signup_date
),

daily_activations AS (
    SELECT
        event_date AS metric_date,
        COUNT(DISTINCT user_id) AS activated_users
    FROM stg_events
    WHERE event_name = 'workspace_created'
    GROUP BY event_date
),

daily_conversions AS (
    SELECT
        paid_start_date AS metric_date,
        COUNT(*) AS new_paid
    FROM stg_subscriptions
    WHERE paid_start_date IS NOT NULL
    GROUP BY paid_start_date
),

daily_churns AS (
    SELECT
        cancel_date AS metric_date,
        COUNT(*) AS churned_users
    FROM stg_subscriptions
    WHERE cancel_date IS NOT NULL
    GROUP BY cancel_date
),

-- O(N log N) MRR & active-paying-customer delta ledger (no CROSS JOIN, preserves historical MRR)
mrr_events AS (
    SELECT paid_start_date AS metric_date, initial_mrr AS mrr_delta, 1 AS user_delta
    FROM stg_subscriptions
    WHERE paid_start_date IS NOT NULL

    UNION ALL

    SELECT plan_change_date AS metric_date, (plan_mrr - initial_mrr) AS mrr_delta, 0 AS user_delta
    FROM stg_subscriptions
    WHERE plan_change_date IS NOT NULL

    UNION ALL

    SELECT cancel_date AS metric_date, -plan_mrr AS mrr_delta, -1 AS user_delta
    FROM stg_subscriptions
    WHERE cancel_date IS NOT NULL
),

daily_ledger AS (
    SELECT
        d.metric_date,
        COALESCE(SUM(m.mrr_delta), 0.0) AS net_mrr_change,
        COALESCE(SUM(m.user_delta), 0)  AS net_user_change
    FROM date_spine d
    LEFT JOIN mrr_events m ON d.metric_date = m.metric_date
    GROUP BY d.metric_date
),

running_totals AS (
    SELECT
        metric_date,
        SUM(net_mrr_change) OVER (ORDER BY metric_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS mrr,
        SUM(net_user_change) OVER (ORDER BY metric_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS active_paying_users
    FROM daily_ledger
),

retention_30d AS (
    SELECT
        u.signup_date AS metric_date,
        COUNT(DISTINCT u.user_id) AS cohort_size,
        COUNT(DISTINCT e.user_id) AS retained_d30
    FROM stg_users u
    LEFT JOIN stg_events e
        ON u.user_id = e.user_id
        AND e.event_date BETWEEN u.signup_date + 28 AND u.signup_date + 32
    GROUP BY u.signup_date
)

SELECT
    d.metric_date,
    COALESCE(ds.new_signups, 0)         AS new_signups,
    COALESCE(da.activated_users, 0)     AS activated_users,
    COALESCE(ca.cohort_7d_activated, 0) AS cohort_7d_activated,
    CASE
        WHEN d.metric_date + 7 <= b.max_event_date
        THEN ROUND(COALESCE(ca.cohort_7d_activated, 0) * 1.0 / NULLIF(ca.cohort_size, 0), 4)
        ELSE NULL
    END AS activation_rate,
    COALESCE(dc.new_paid, 0)            AS new_paid,
    COALESCE(dch.churned_users, 0)      AS churned_users,
    rt.active_paying_users,
    ROUND(COALESCE(dch.churned_users, 0) * 1.0 / NULLIF(rt.active_paying_users + COALESCE(dch.churned_users, 0), 0), 4) AS daily_churn_rate,
    CASE
        WHEN d.metric_date + 32 <= b.max_event_date
        THEN ROUND(COALESCE(r.retained_d30, 0) * 1.0 / NULLIF(r.cohort_size, 0), 4)
        ELSE NULL
    END AS d30_retention_rate,
    ROUND(rt.mrr, 2) AS mrr
FROM date_spine d
CROSS JOIN bounds b
LEFT JOIN daily_signups ds      ON d.metric_date = ds.metric_date
LEFT JOIN cohort_activations ca ON d.metric_date = ca.metric_date
LEFT JOIN daily_activations da  ON d.metric_date = da.metric_date
LEFT JOIN daily_conversions dc  ON d.metric_date = dc.metric_date
LEFT JOIN daily_churns dch      ON d.metric_date = dch.metric_date
LEFT JOIN running_totals rt     ON d.metric_date = rt.metric_date
LEFT JOIN retention_30d r       ON d.metric_date = r.metric_date
ORDER BY d.metric_date;
