-- ============================================================================
-- Domain: Conversion
-- File: sql/conversion/01_free_and_trial_conversion.sql
--
-- 1. Business Question:
--    How do free-to-paid and trial-to-paid conversion rates vary by signup
--    plan, acquisition channel, and company size?
--
-- 2. Metric Definition:
--    Paid Conversion Rate = users with non-null paid_start_date / total users.
--    Median Days to Convert = median(paid_start_date - signup_date) for converted users.
--
-- 3. Expected Output Structure:
--    Grouped rows by (signup_plan, acquisition_channel) with conversion rates,
--    median days to convert, and Pro vs Enterprise tier mix.
--
-- 4. Explanation:
--    Joins stg_users and stg_subscriptions using conditional aggregations to
--    separate free-to-paid from trial-to-paid performance.
-- ============================================================================

SELECT
    u.signup_plan,
    u.acquisition_channel,
    COUNT(*) AS total_users,
    SUM(CASE WHEN s.paid_start_date IS NOT NULL THEN 1 ELSE 0 END) AS paid_users,
    ROUND(SUM(CASE WHEN s.paid_start_date IS NOT NULL THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS conversion_rate,
    SUM(CASE WHEN s.initial_paid_tier = 'pro'        THEN 1 ELSE 0 END) AS pro_conversions,
    SUM(CASE WHEN s.initial_paid_tier = 'enterprise' THEN 1 ELSE 0 END) AS enterprise_conversions,
    ROUND(MEDIAN(CASE
        WHEN s.paid_start_date IS NOT NULL
        THEN DATEDIFF('day', u.signup_date, s.paid_start_date)
    END), 1) AS median_days_to_convert
FROM stg_users u
INNER JOIN stg_subscriptions s ON u.user_id = s.user_id
GROUP BY u.signup_plan, u.acquisition_channel
ORDER BY u.signup_plan, conversion_rate DESC;
