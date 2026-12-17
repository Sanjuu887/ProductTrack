-- ============================================================================
-- Domain: Retention
-- File: sql/retention/02_weekly_cohort_retention.sql
--
-- 1. Business Question:
--    How does weekly user retention evolve across signup cohorts from Week 0
--    through Week 12?
--
-- 2. Metric Definition:
--    Weekly Cohort Retention(w) = distinct users active in week w after signup
--    divided by cohort size, restricted to fully observed cohort-week cells.
--
-- 3. Expected Output Structure:
--    Aggregate average retention curve across all mature cohorts by weeks_since_signup.
--
-- 4. Explanation:
--    Queries the right-censored mart_cohort_retention table and summarizes mean,
--    min, and max retention rates across cohorts for each week offset.
-- ============================================================================

SELECT
    weeks_since_signup,
    COUNT(*) AS mature_cohorts,
    SUM(cohort_size) AS total_eligible_users,
    SUM(active_users) AS total_active_users,
    ROUND(SUM(active_users) * 1.0 / NULLIF(SUM(cohort_size), 0), 4) AS weighted_retention_rate,
    ROUND(MIN(retention_rate), 4) AS min_cohort_rate,
    ROUND(MAX(retention_rate), 4) AS max_cohort_rate
FROM mart_cohort_retention
GROUP BY weeks_since_signup
ORDER BY weeks_since_signup;
