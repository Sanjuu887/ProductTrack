CREATE OR REPLACE TABLE mart_engagement_daily AS
WITH date_spine AS (
    SELECT UNNEST(GENERATE_SERIES(
        (SELECT MIN(signup_date) FROM stg_users),
        (SELECT MAX(event_date) FROM stg_events),
        INTERVAL 1 DAY
    ))::DATE AS metric_date
),

daily_stats AS (
    SELECT
        event_date AS metric_date,
        COUNT(*) AS daily_events,
        COUNT(DISTINCT session_id) AS daily_sessions,
        COUNT(DISTINCT user_id) AS dau
    FROM stg_events
    GROUP BY event_date
),

daily_active_users AS (
    SELECT DISTINCT
        event_date,
        user_id
    FROM stg_events
),

rolling_active AS (
    SELECT
        d.metric_date,
        COUNT(DISTINCT CASE
            WHEN a.event_date BETWEEN d.metric_date - 6 AND d.metric_date THEN a.user_id
        END) AS wau,
        COUNT(DISTINCT a.user_id) AS mau
    FROM date_spine d
    LEFT JOIN daily_active_users a
        ON a.event_date BETWEEN d.metric_date - 29 AND d.metric_date
    GROUP BY d.metric_date
)

SELECT
    d.metric_date,
    COALESCE(ds.dau, 0)            AS dau,
    COALESCE(ra.wau, 0)            AS wau,
    COALESCE(ra.mau, 0)            AS mau,
    ROUND(COALESCE(ds.dau, 0) * 1.0 / NULLIF(ra.mau, 0), 4) AS dau_mau_ratio,
    COALESCE(ds.daily_events, 0)   AS daily_events,
    COALESCE(ds.daily_sessions, 0) AS daily_sessions,
    ROUND(COALESCE(ds.daily_events, 0) * 1.0 / NULLIF(ds.dau, 0), 2)   AS events_per_dau,
    ROUND(COALESCE(ds.daily_sessions, 0) * 1.0 / NULLIF(ds.dau, 0), 2) AS sessions_per_dau
FROM date_spine d
LEFT JOIN daily_stats ds   ON d.metric_date = ds.metric_date
LEFT JOIN rolling_active ra ON d.metric_date = ra.metric_date
ORDER BY d.metric_date;
