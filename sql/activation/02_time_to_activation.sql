-- ============================================================================
-- Domain: Activation
-- File: sql/activation/02_time_to_activation.sql
--
-- 1. Business Question:
--    How long does it take users to reach product activation (workspace_created)
--    and first value (first_project) across company sizes?
--
-- 2. Metric Definition:
--    Time to activation = hours elapsed between signup and workspace_created.
--    Time to first value = hours elapsed between signup and first_project.
--
-- 3. Expected Output Structure:
--    One row per company_size with activated_users, median/P75/avg hours to
--    activate, and median hours to first project.
--
-- 4. Explanation:
--    Computes per-user milestone timestamps in a CTE and uses PERCENTILE_CONT
--    window/aggregate functions to avoid skew from long-tail users.
-- ============================================================================

WITH milestone_times AS (
    SELECT
        u.user_id,
        u.company_size,
        MIN(CASE WHEN e.event_name = 'signup'            THEN e.event_ts END) AS t_signup,
        MIN(CASE WHEN e.event_name = 'workspace_created' THEN e.event_ts END) AS t_workspace,
        MIN(CASE WHEN e.event_name = 'first_project'     THEN e.event_ts END) AS t_project
    FROM stg_users u
    INNER JOIN stg_events e ON u.user_id = e.user_id
    WHERE e.event_name IN ('signup', 'workspace_created', 'first_project')
    GROUP BY u.user_id, u.company_size
)
SELECT
    company_size,
    COUNT(t_workspace) AS activated_users,
    ROUND(MEDIAN(EPOCH(t_workspace - t_signup) / 3600.0), 2) AS median_hours_to_activate,
    ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY EPOCH(t_workspace - t_signup) / 3600.0), 2) AS p75_hours_to_activate,
    ROUND(AVG(EPOCH(t_workspace - t_signup) / 3600.0), 2)    AS avg_hours_to_activate,
    COUNT(t_project) AS project_users,
    ROUND(MEDIAN(EPOCH(t_project - t_signup) / 3600.0), 2)   AS median_hours_to_first_project
FROM milestone_times
WHERE t_workspace IS NOT NULL AND t_workspace >= t_signup
GROUP BY company_size
ORDER BY median_hours_to_activate ASC;
