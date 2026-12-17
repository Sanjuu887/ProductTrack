CREATE OR REPLACE TABLE mart_feature_adoption AS
WITH feature_events AS (
    SELECT
        e.user_id,
        e.event_name AS feature_name,
        s.plan_tier,
        COUNT(*) AS event_count
    FROM stg_events e
    INNER JOIN stg_subscriptions s ON e.user_id = s.user_id
    WHERE e.event_name IN (
        'dashboard_viewed',
        'feature_used',
        'report_exported',
        'automation_run',
        'integration_connected',
        'settings_changed',
        'page_view'
    )
    GROUP BY e.user_id, e.event_name, s.plan_tier
),

tier_totals AS (
    SELECT
        COALESCE(plan_tier, 'overall') AS plan_tier,
        COUNT(*) AS total_users
    FROM stg_subscriptions
    GROUP BY GROUPING SETS ((), (plan_tier))
),

agg AS (
    SELECT
        feature_name,
        COALESCE(plan_tier, 'overall') AS plan_tier,
        COUNT(DISTINCT user_id) AS adopted_users,
        SUM(event_count) AS total_events
    FROM feature_events
    GROUP BY GROUPING SETS ((feature_name), (feature_name, plan_tier))
)

SELECT
    a.feature_name,
    a.plan_tier,
    a.adopted_users,
    t.total_users AS eligible_users,
    ROUND(a.adopted_users * 1.0 / NULLIF(t.total_users, 0), 4) AS adoption_rate,
    a.total_events,
    ROUND(a.total_events * 1.0 / NULLIF(a.adopted_users, 0), 2) AS events_per_adopter
FROM agg a
INNER JOIN tier_totals t ON a.plan_tier = t.plan_tier
ORDER BY a.plan_tier, a.adopted_users DESC;
