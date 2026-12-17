-- ============================================================================
-- Domain: Churn
-- File: sql/churn/01_churn_by_segment_and_inactivity.sql
--
-- 1. Business Question:
--    How do subscription churn rates vary by plan tier and company size, and
--    how do we distinguish cancelled subscriptions from inactive active accounts?
--
-- 2. Metric Definition:
--    Subscription Churn Rate = paid users with cancel_date IS NOT NULL divided
--    by total paid users. Behavioral Inactivity (at-risk active) = active paid
--    users with >= 30 days since their last recorded event as of dataset end.
--
-- 3. Expected Output Structure:
--    One row per (plan_tier, company_size) showing paid users, cancelled users,
--    churn rate, active users, and behaviorally inactive (>=30d) active users.
--
-- 4. Explanation:
--    Explicitly separates contractual subscription cancellation from behavioral
--    inactivity among currently paying accounts.
-- ============================================================================

WITH bounds AS (
    SELECT MAX(event_date) AS max_event_date FROM stg_events
),
user_last_event AS (
    SELECT
        user_id,
        MAX(event_date) AS last_event_date,
        COUNT(*) AS total_events
    FROM stg_events
    GROUP BY user_id
)
SELECT
    s.plan_tier,
    u.company_size,
    COUNT(*) AS total_paid_ever,
    SUM(CASE WHEN s.cancel_date IS NOT NULL THEN 1 ELSE 0 END) AS cancelled_users,
    ROUND(SUM(CASE WHEN s.cancel_date IS NOT NULL THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS subscription_churn_rate,
    SUM(CASE WHEN s.cancel_date IS NULL THEN 1 ELSE 0 END) AS currently_active_paid,
    SUM(CASE
        WHEN s.cancel_date IS NULL
         AND DATEDIFF('day', ule.last_event_date, b.max_event_date) >= 30
        THEN 1 ELSE 0
    END) AS inactive_30d_active_paid
FROM stg_subscriptions s
INNER JOIN stg_users u        ON s.user_id = u.user_id
LEFT JOIN user_last_event ule ON s.user_id = ule.user_id
CROSS JOIN bounds b
WHERE s.paid_start_date IS NOT NULL
GROUP BY s.plan_tier, u.company_size
ORDER BY subscription_churn_rate DESC;
