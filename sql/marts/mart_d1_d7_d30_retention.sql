CREATE OR REPLACE TABLE mart_d1_d7_d30_retention AS
WITH bounds AS (
    SELECT MAX(event_date) AS max_event_date FROM stg_events
),

user_activity_days AS (
    SELECT DISTINCT
        e.user_id,
        DATEDIFF('day', u.signup_date, e.event_date) AS days_since_signup
    FROM stg_events e
    INNER JOIN stg_users u ON e.user_id = u.user_id
    WHERE e.event_date >= u.signup_date
      AND DATEDIFF('day', u.signup_date, e.event_date) <= 35
),

user_flags AS (
    SELECT
        u.user_id,
        DATE_TRUNC('month', u.signup_date)::DATE AS signup_month,
        u.acquisition_channel,
        u.company_size,
        u.signup_plan,
        -- Strict observation window eligibility (right-censored)
        CASE WHEN u.signup_date + 1  <= b.max_event_date THEN 1 ELSE 0 END AS eligible_d1,
        CASE WHEN u.signup_date + 7  <= b.max_event_date THEN 1 ELSE 0 END AS eligible_d7,
        CASE WHEN u.signup_date + 30 <= b.max_event_date THEN 1 ELSE 0 END AS eligible_d30,
        MAX(CASE WHEN ua.days_since_signup = 1                THEN 1 ELSE 0 END) AS active_d1,
        MAX(CASE WHEN ua.days_since_signup BETWEEN 6 AND 8    THEN 1 ELSE 0 END) AS active_d7,
        MAX(CASE WHEN ua.days_since_signup BETWEEN 28 AND 32  THEN 1 ELSE 0 END) AS active_d30
    FROM stg_users u
    CROSS JOIN bounds b
    LEFT JOIN user_activity_days ua ON u.user_id = ua.user_id
    GROUP BY
        u.user_id,
        DATE_TRUNC('month', u.signup_date)::DATE,
        u.acquisition_channel,
        u.company_size,
        u.signup_plan,
        u.signup_date,
        b.max_event_date
)

SELECT
    signup_month,
    COUNT(*) AS signups,
    SUM(eligible_d1)  AS eligible_d1_users,
    SUM(eligible_d7)  AS eligible_d7_users,
    SUM(eligible_d30) AS eligible_d30_users,
    SUM(CASE WHEN eligible_d1 = 1  THEN active_d1  ELSE 0 END) AS retained_d1_users,
    SUM(CASE WHEN eligible_d7 = 1  THEN active_d7  ELSE 0 END) AS retained_d7_users,
    SUM(CASE WHEN eligible_d30 = 1 THEN active_d30 ELSE 0 END) AS retained_d30_users,
    ROUND(SUM(CASE WHEN eligible_d1 = 1  THEN active_d1  ELSE 0 END) * 1.0 / NULLIF(SUM(eligible_d1), 0), 4)  AS d1_retention_rate,
    ROUND(SUM(CASE WHEN eligible_d7 = 1  THEN active_d7  ELSE 0 END) * 1.0 / NULLIF(SUM(eligible_d7), 0), 4)  AS d7_retention_rate,
    ROUND(SUM(CASE WHEN eligible_d30 = 1 THEN active_d30 ELSE 0 END) * 1.0 / NULLIF(SUM(eligible_d30), 0), 4) AS d30_retention_rate
FROM user_flags
GROUP BY signup_month
ORDER BY signup_month;
