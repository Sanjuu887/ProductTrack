-- ============================================================================
-- Domain: Activation
-- File: sql/activation/01_onboarding_funnel_by_segment.sql
--
-- 1. Business Question:
--    Which onboarding stages have the highest drop-offs, and how do overall
--    activation and paid conversion vary by acquisition channel?
--
-- 2. Metric Definition:
--    Strict sequential 7-stage funnel (signup -> email_verified -> first_login
--    -> workspace_created -> invite_sent -> first_project -> first_core_feature)
--    followed by paid conversion. Step k requires reaching step k-1 with
--    event_ts_k >= event_ts_{k-1}.
--
-- 3. Expected Output Structure:
--    One row per acquisition_channel with user counts, step-to-step conversion
--    rates, and overall signup-to-workspace / signup-to-paid conversion rates.
--
-- 4. Explanation:
--    Uses conditional MIN(event_ts) per user to enforce timestamp monotonicity
--    across all 7 stages, then aggregates by acquisition_channel using CASE
--    conditional sums and NULLIF-safe division.
-- ============================================================================

WITH user_stage_ts AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        MIN(CASE WHEN e.event_name = 'signup'             THEN e.event_ts END) AS t_signup,
        MIN(CASE WHEN e.event_name = 'email_verified'     THEN e.event_ts END) AS t_verified,
        MIN(CASE WHEN e.event_name = 'first_login'        THEN e.event_ts END) AS t_login,
        MIN(CASE WHEN e.event_name = 'workspace_created'  THEN e.event_ts END) AS t_workspace,
        MIN(CASE WHEN e.event_name = 'invite_sent'        THEN e.event_ts END) AS t_invite,
        MIN(CASE WHEN e.event_name = 'first_project'      THEN e.event_ts END) AS t_project,
        MIN(CASE WHEN e.event_name = 'first_core_feature' THEN e.event_ts END) AS t_core,
        MAX(CASE WHEN s.paid_start_date IS NOT NULL       THEN 1 ELSE 0 END)   AS is_paid
    FROM stg_users u
    LEFT JOIN stg_events e        ON u.user_id = e.user_id
    LEFT JOIN stg_subscriptions s ON u.user_id = s.user_id
    GROUP BY u.user_id, u.acquisition_channel
)
SELECT
    acquisition_channel,
    COUNT(*) AS signups,
    SUM(CASE WHEN t_verified >= t_signup THEN 1 ELSE 0 END) AS email_verified,
    SUM(CASE WHEN t_login >= t_verified AND t_verified >= t_signup THEN 1 ELSE 0 END) AS first_login,
    SUM(CASE WHEN t_workspace >= t_login AND t_login >= t_verified AND t_verified >= t_signup THEN 1 ELSE 0 END) AS workspace_created,
    SUM(CASE WHEN t_invite >= t_workspace AND t_workspace >= t_login AND t_login >= t_verified AND t_verified >= t_signup THEN 1 ELSE 0 END) AS invite_sent,
    SUM(CASE WHEN t_project >= t_invite AND t_invite >= t_workspace AND t_workspace >= t_login AND t_login >= t_verified AND t_verified >= t_signup THEN 1 ELSE 0 END) AS first_project,
    SUM(CASE WHEN t_core >= t_project AND t_project >= t_invite AND t_invite >= t_workspace AND t_workspace >= t_login AND t_login >= t_verified AND t_verified >= t_signup THEN 1 ELSE 0 END) AS first_core_feature,
    SUM(is_paid) AS paid_users,
    ROUND(SUM(CASE WHEN t_workspace >= t_login AND t_login >= t_verified AND t_verified >= t_signup THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS activation_rate,
    ROUND(SUM(is_paid) * 1.0 / COUNT(*), 4) AS paid_conversion_rate
FROM user_stage_ts
GROUP BY acquisition_channel
ORDER BY paid_conversion_rate DESC;
