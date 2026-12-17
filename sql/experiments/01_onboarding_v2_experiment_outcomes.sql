-- ============================================================================
-- Domain: Experiments
-- File: sql/experiments/01_onboarding_v2_experiment_outcomes.sql
--
-- 1. Business Question:
--    Did the onboarding_v2 experiment improve 7-day activation without hurting
--    downstream project completion or paid conversion?
--
-- 2. Metric Definition:
--    Primary metric: 7-day post-assignment workspace_created rate.
--    Secondary metrics: 14-day first_project rate and overall paid conversion.
--    Control vs Treatment compared side-by-side with LAG() lift calculation.
--
-- 3. Expected Output Structure:
--    Overall summary rows for control and treatment with sample share,
--    primary activation rate, secondary project/paid rates, and absolute lift.
--
-- 4. Explanation:
--    Reads mart_experiment_results (all-channel rollup) and computes sample
--    allocation and absolute lift via window functions.
-- ============================================================================

SELECT
    experiment_name,
    variant,
    users,
    ROUND(users * 1.0 / SUM(users) OVER (PARTITION BY experiment_name), 4) AS sample_share,
    activated_users,
    activation_rate,
    ROUND(activation_rate - LAG(activation_rate) OVER (PARTITION BY experiment_name ORDER BY variant), 4) AS absolute_lift_vs_control,
    project_rate,
    paid_conversion_rate
FROM mart_experiment_results
WHERE acquisition_channel = 'all'
ORDER BY variant;
