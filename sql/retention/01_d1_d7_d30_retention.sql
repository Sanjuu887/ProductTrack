-- ============================================================================
-- Domain: Retention
-- File: sql/retention/01_d1_d7_d30_retention.sql
--
-- 1. Business Question:
--    What percentage of users return after 1, 7, and 30 days, and how does
--    retention differ by acquisition channel (excluding immature cohorts)?
--
-- 2. Metric Definition:
--    D1 = active on day 1 after signup (eligible if signup_date + 1 <= max_date).
--    D7 = active on days 6-8 after signup (eligible if signup_date + 7 <= max_date).
--    D30 = active on days 28-32 after signup (eligible if signup_date + 30 <= max_date).
--
-- 3. Expected Output Structure:
--    One row per acquisition_channel with eligible cohort sizes and D1/D7/D30 rates.
--
-- 4. Explanation:
--    Strictly censors cohorts whose observation window has not yet elapsed so
--    recent signups never artificially depress retention rates.
-- ============================================================================

WITH bounds AS (
    SELECT MAX(event_date) AS max_event_date FROM stg_events
),
user_days AS (
    SELECT DISTINCT
        e.user_id,
        DATEDIFF('day', u.signup_date, e.event_date) AS day_num
    FROM stg_events e
    INNER JOIN stg_users u ON e.user_id = u.user_id
    WHERE e.event_date >= u.signup_date
      AND DATEDIFF('day', u.signup_date, e.event_date) <= 32
),
user_retention AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        CASE WHEN u.signup_date + 1  <= b.max_event_date THEN 1 ELSE 0 END AS elig_d1,
        CASE WHEN u.signup_date + 7  <= b.max_event_date THEN 1 ELSE 0 END AS elig_d7,
        CASE WHEN u.signup_date + 30 <= b.max_event_date THEN 1 ELSE 0 END AS elig_d30,
        MAX(CASE WHEN ud.day_num = 1               THEN 1 ELSE 0 END) AS ret_d1,
        MAX(CASE WHEN ud.day_num BETWEEN 6 AND 8   THEN 1 ELSE 0 END) AS ret_d7,
        MAX(CASE WHEN ud.day_num BETWEEN 28 AND 32 THEN 1 ELSE 0 END) AS ret_d30
    FROM stg_users u
    CROSS JOIN bounds b
    LEFT JOIN user_days ud ON u.user_id = ud.user_id
    GROUP BY u.user_id, u.acquisition_channel, u.signup_date, b.max_event_date
)
SELECT
    acquisition_channel,
    COUNT(*) AS total_users,
    SUM(elig_d30) AS eligible_d30_users,
    ROUND(SUM(CASE WHEN elig_d1 = 1  THEN ret_d1  ELSE 0 END) * 1.0 / NULLIF(SUM(elig_d1), 0), 4)  AS d1_retention_rate,
    ROUND(SUM(CASE WHEN elig_d7 = 1  THEN ret_d7  ELSE 0 END) * 1.0 / NULLIF(SUM(elig_d7), 0), 4)  AS d7_retention_rate,
    ROUND(SUM(CASE WHEN elig_d30 = 1 THEN ret_d30 ELSE 0 END) * 1.0 / NULLIF(SUM(elig_d30), 0), 4) AS d30_retention_rate
FROM user_retention
GROUP BY acquisition_channel
ORDER BY d30_retention_rate DESC;
