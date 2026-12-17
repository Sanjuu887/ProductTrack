CREATE OR REPLACE TABLE mart_cohort_retention AS
WITH bounds AS (
    SELECT MAX(event_date) AS max_event_date FROM stg_events
),

cohort_base AS (
    SELECT
        user_id,
        DATE_TRUNC('week', signup_date)::DATE AS cohort_week
    FROM stg_users
),

cohort_sizes AS (
    SELECT
        cohort_week,
        COUNT(DISTINCT user_id) AS cohort_size
    FROM cohort_base
    GROUP BY cohort_week
),

activity AS (
    SELECT DISTINCT
        user_id,
        DATE_TRUNC('week', event_date)::DATE AS activity_week
    FROM stg_events
),

cohort_activity AS (
    SELECT
        c.cohort_week,
        DATEDIFF('week', c.cohort_week, a.activity_week) AS weeks_since_signup,
        COUNT(DISTINCT c.user_id) AS active_users
    FROM cohort_base c
    INNER JOIN activity a ON c.user_id = a.user_id
    WHERE a.activity_week >= c.cohort_week
    GROUP BY c.cohort_week, DATEDIFF('week', c.cohort_week, a.activity_week)
)

SELECT
    ca.cohort_week,
    ca.weeks_since_signup,
    ca.active_users,
    cs.cohort_size,
    ROUND(ca.active_users * 1.0 / NULLIF(cs.cohort_size, 0), 4) AS retention_rate
FROM cohort_activity ca
INNER JOIN cohort_sizes cs ON ca.cohort_week = cs.cohort_week
CROSS JOIN bounds b
-- Right-censoring: require the full cohort observation week to have elapsed
WHERE ca.weeks_since_signup <= 12
  AND ca.cohort_week + CAST((ca.weeks_since_signup * 7 + 6) AS INTEGER) <= b.max_event_date
ORDER BY ca.cohort_week, ca.weeks_since_signup;
