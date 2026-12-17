-- ============================================================================
-- Domain: Engagement
-- File: sql/engagement/01_dau_wau_mau_stickiness.sql
--
-- 1. Business Question:
--    How do Daily, Weekly, and Monthly Active Users (DAU/WAU/MAU), stickiness,
--    and session intensity trend by month?
--
-- 2. Metric Definition:
--    Stickiness = DAU / MAU. Monthly summary aggregates daily DAU, WAU, MAU,
--    events/DAU, and sessions/DAU from mart_engagement_daily, plus month-over-
--    month MAU growth via LAG().
--
-- 3. Expected Output Structure:
--    One row per calendar month with avg DAU, avg WAU, ending MAU, stickiness,
--    events/DAU, sessions/DAU, and MoM MAU growth %.
--
-- 4. Explanation:
--    Demonstrates window functions (LAG, FIRST_VALUE/LAST_VALUE) on top of
--    daily rolling active-user calculations.
-- ============================================================================

WITH monthly_eng AS (
    SELECT
        DATE_TRUNC('month', metric_date)::DATE AS metric_month,
        ROUND(AVG(dau), 1)              AS avg_dau,
        ROUND(AVG(wau), 1)              AS avg_wau,
        MAX(mau)                        AS peak_mau,
        ROUND(AVG(dau_mau_ratio), 4)    AS avg_stickiness,
        ROUND(AVG(events_per_dau), 2)   AS avg_events_per_dau,
        ROUND(AVG(sessions_per_dau), 2) AS avg_sessions_per_dau
    FROM mart_engagement_daily
    GROUP BY 1
)
SELECT
    metric_month,
    avg_dau,
    avg_wau,
    peak_mau,
    avg_stickiness,
    avg_events_per_dau,
    avg_sessions_per_dau,
    ROUND(
        (peak_mau - LAG(peak_mau) OVER (ORDER BY metric_month)) * 1.0
        / NULLIF(LAG(peak_mau) OVER (ORDER BY metric_month), 0),
        4
    ) AS mom_mau_growth
FROM monthly_eng
ORDER BY metric_month;
