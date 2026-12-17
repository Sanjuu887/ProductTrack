-- ============================================================================
-- Domain: Customer Segmentation
-- File: sql/customer_segmentation/01_user_rfm_features.sql
--
-- 1. Business Question:
--    What are the behavioral Recency, Frequency, and Monetization (RFM)
--    profiles across active and churned SaaS users?
--
-- 2. Metric Definition:
--    Recency = days from user's last event to dataset end date.
--    Frequency = total distinct active days & total sessions.
--    Monetary = active_mrr (or plan_mrr).
--
-- 3. Expected Output Structure:
--    Aggregated RFM summary by subscription_status (active, churned, trial, free).
--
-- 4. Explanation:
--    Computes user-level RFM metrics via CTE and summarizes quartile/mean
--    distributions by subscription_status for downstream clustering validation.
-- ============================================================================

WITH bounds AS (
    SELECT MAX(event_date) AS max_event_date FROM stg_events
),
user_rfm AS (
    SELECT
        u.user_id,
        s.subscription_status,
        s.plan_mrr,
        DATEDIFF('day', MAX(e.event_date), b.max_event_date) AS recency_days,
        COUNT(DISTINCT e.event_date) AS active_days,
        COUNT(DISTINCT e.session_id) AS total_sessions,
        COUNT(e.event_id)            AS total_events
    FROM stg_users u
    INNER JOIN stg_subscriptions s ON u.user_id = s.user_id
    INNER JOIN stg_events e        ON u.user_id = e.user_id
    CROSS JOIN bounds b
    GROUP BY u.user_id, s.subscription_status, s.plan_mrr, b.max_event_date
)
SELECT
    subscription_status,
    COUNT(*) AS users,
    ROUND(AVG(recency_days), 1)   AS avg_recency_days,
    ROUND(MEDIAN(recency_days), 1) AS median_recency_days,
    ROUND(AVG(active_days), 1)    AS avg_active_days,
    ROUND(AVG(total_sessions), 1) AS avg_sessions,
    ROUND(AVG(total_events), 1)   AS avg_events,
    ROUND(AVG(plan_mrr), 2)       AS avg_plan_mrr
FROM user_rfm
GROUP BY subscription_status
ORDER BY avg_events DESC;
