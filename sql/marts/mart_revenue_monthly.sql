CREATE OR REPLACE TABLE mart_revenue_monthly AS
WITH month_spine AS (
    SELECT DISTINCT DATE_TRUNC('month', signup_date)::DATE AS metric_month
    FROM stg_users
),

monthly_signups AS (
    SELECT
        DATE_TRUNC('month', signup_date)::DATE AS metric_month,
        COUNT(*) AS new_signups,
        SUM(CASE WHEN signup_plan = 'trial' THEN 1 ELSE 0 END) AS trial_signups
    FROM stg_users
    GROUP BY 1
),

monthly_movements AS (
    SELECT
        DATE_TRUNC('month', paid_start_date)::DATE AS metric_month,
        COUNT(*) AS new_paid_users,
        SUM(initial_mrr) AS new_mrr,
        0.0 AS expansion_mrr,
        0.0 AS contraction_mrr,
        0.0 AS churned_mrr,
        0 AS churned_users
    FROM stg_subscriptions
    WHERE paid_start_date IS NOT NULL
    GROUP BY 1

    UNION ALL

    SELECT
        DATE_TRUNC('month', plan_change_date)::DATE AS metric_month,
        0 AS new_paid_users,
        0.0 AS new_mrr,
        SUM(CASE WHEN plan_change_type = 'upgrade'   THEN plan_mrr - initial_mrr ELSE 0.0 END) AS expansion_mrr,
        SUM(CASE WHEN plan_change_type = 'downgrade' THEN initial_mrr - plan_mrr ELSE 0.0 END) AS contraction_mrr,
        0.0 AS churned_mrr,
        0 AS churned_users
    FROM stg_subscriptions
    WHERE plan_change_date IS NOT NULL
    GROUP BY 1

    UNION ALL

    SELECT
        DATE_TRUNC('month', cancel_date)::DATE AS metric_month,
        0 AS new_paid_users,
        0.0 AS new_mrr,
        0.0 AS expansion_mrr,
        0.0 AS contraction_mrr,
        SUM(plan_mrr) AS churned_mrr,
        COUNT(*) AS churned_users
    FROM stg_subscriptions
    WHERE cancel_date IS NOT NULL
    GROUP BY 1
),

agg_movements AS (
    SELECT
        m.metric_month,
        COALESCE(SUM(mm.new_paid_users), 0)  AS new_paid_users,
        COALESCE(SUM(mm.churned_users), 0)   AS churned_users,
        COALESCE(SUM(mm.new_mrr), 0.0)       AS new_mrr,
        COALESCE(SUM(mm.expansion_mrr), 0.0) AS expansion_mrr,
        COALESCE(SUM(mm.contraction_mrr), 0.0) AS contraction_mrr,
        COALESCE(SUM(mm.churned_mrr), 0.0)   AS churned_mrr
    FROM month_spine m
    LEFT JOIN monthly_movements mm ON m.metric_month = mm.metric_month
    GROUP BY m.metric_month
)

SELECT
    a.metric_month,
    COALESCE(ms.new_signups, 0)   AS new_signups,
    COALESCE(ms.trial_signups, 0) AS trial_signups,
    a.new_paid_users,
    a.churned_users,
    ROUND(a.new_mrr, 2)         AS new_mrr,
    ROUND(a.expansion_mrr, 2)   AS expansion_mrr,
    ROUND(a.contraction_mrr, 2) AS contraction_mrr,
    ROUND(a.churned_mrr, 2)     AS churned_mrr,
    ROUND(a.new_mrr + a.expansion_mrr - a.contraction_mrr - a.churned_mrr, 2) AS net_new_mrr,
    ROUND(SUM(a.new_mrr + a.expansion_mrr - a.contraction_mrr - a.churned_mrr)
        OVER (ORDER BY a.metric_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS ending_mrr,
    SUM(a.new_paid_users - a.churned_users)
        OVER (ORDER BY a.metric_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS active_paying_users,
    ROUND(
        SUM(a.new_mrr + a.expansion_mrr - a.contraction_mrr - a.churned_mrr)
            OVER (ORDER BY a.metric_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / NULLIF(
            SUM(a.new_paid_users - a.churned_users)
                OVER (ORDER BY a.metric_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
            0
        ),
        2
    ) AS arpu
FROM agg_movements a
LEFT JOIN monthly_signups ms ON a.metric_month = ms.metric_month
ORDER BY a.metric_month;
