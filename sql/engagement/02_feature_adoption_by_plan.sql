-- ============================================================================
-- Domain: Engagement
-- File: sql/engagement/02_feature_adoption_by_plan.sql
--
-- 1. Business Question:
--    Which product features generate the highest adoption and usage intensity,
--    and how does adoption differ between paid (Pro/Enterprise) and unpaid users?
--
-- 2. Metric Definition:
--    Feature Adoption Rate = distinct users firing feature >= 1 time divided by
--    total users in that segment.
--
-- 3. Expected Output Structure:
--    One row per feature showing overall adoption, unpaid adoption, paid
--    adoption, paid-vs-unpaid lift, and usage rank.
--
-- 4. Explanation:
--    Uses conditional aggregation and RANK() window function across the 7
--    post-onboarding core product features.
-- ============================================================================

WITH user_features AS (
    SELECT
        u.user_id,
        CASE WHEN s.paid_start_date IS NOT NULL THEN 'paid' ELSE 'unpaid' END AS monetized_group,
        e.event_name AS feature_name,
        COUNT(*) AS event_count
    FROM stg_users u
    INNER JOIN stg_subscriptions s ON u.user_id = s.user_id
    INNER JOIN stg_events e        ON u.user_id = e.user_id
    WHERE e.event_name IN (
        'dashboard_viewed', 'feature_used', 'report_exported',
        'automation_run', 'integration_connected', 'settings_changed', 'page_view'
    )
    GROUP BY 1, 2, 3
),
group_sizes AS (
    SELECT
        COUNT(*) AS total_users,
        SUM(CASE WHEN paid_start_date IS NOT NULL THEN 1 ELSE 0 END) AS paid_users,
        SUM(CASE WHEN paid_start_date IS NULL THEN 1 ELSE 0 END) AS unpaid_users
    FROM stg_subscriptions
)
SELECT
    uf.feature_name,
    COUNT(DISTINCT uf.user_id) AS total_adopters,
    ROUND(COUNT(DISTINCT uf.user_id) * 1.0 / gs.total_users, 4) AS overall_adoption_rate,
    ROUND(COUNT(DISTINCT CASE WHEN uf.monetized_group = 'paid' THEN uf.user_id END) * 1.0 / gs.paid_users, 4) AS paid_adoption_rate,
    ROUND(COUNT(DISTINCT CASE WHEN uf.monetized_group = 'unpaid' THEN uf.user_id END) * 1.0 / gs.unpaid_users, 4) AS unpaid_adoption_rate,
    SUM(uf.event_count) AS total_events,
    RANK() OVER (ORDER BY COUNT(DISTINCT uf.user_id) DESC) AS adoption_rank
FROM user_features uf
CROSS JOIN group_sizes gs
GROUP BY uf.feature_name, gs.total_users, gs.paid_users, gs.unpaid_users
ORDER BY adoption_rank;
