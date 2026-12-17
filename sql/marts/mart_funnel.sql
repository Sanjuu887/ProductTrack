CREATE OR REPLACE TABLE mart_funnel AS
WITH user_stage_ts AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        u.company_size,
        u.signup_plan,
        MIN(CASE WHEN e.event_name = 'signup'             THEN e.event_ts END) AS t_signup,
        MIN(CASE WHEN e.event_name = 'email_verified'     THEN e.event_ts END) AS t_verified,
        MIN(CASE WHEN e.event_name = 'first_login'        THEN e.event_ts END) AS t_login,
        MIN(CASE WHEN e.event_name = 'workspace_created'  THEN e.event_ts END) AS t_workspace,
        MIN(CASE WHEN e.event_name = 'invite_sent'        THEN e.event_ts END) AS t_invite,
        MIN(CASE WHEN e.event_name = 'first_project'      THEN e.event_ts END) AS t_project,
        MIN(CASE WHEN e.event_name = 'first_core_feature' THEN e.event_ts END) AS t_core,
        MAX(CASE WHEN s.paid_start_date IS NOT NULL       THEN 1 ELSE 0 END)   AS has_paid
    FROM stg_users u
    LEFT JOIN stg_events e        ON u.user_id = e.user_id
    LEFT JOIN stg_subscriptions s ON u.user_id = s.user_id
    GROUP BY u.user_id, u.acquisition_channel, u.company_size, u.signup_plan
),

strict_steps AS (
    SELECT
        user_id,
        acquisition_channel,
        company_size,
        signup_plan,
        CASE WHEN t_signup IS NOT NULL THEN 1 ELSE 0 END AS reached_signup,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup THEN 1 ELSE 0 END AS reached_verified,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup AND t_login >= t_verified THEN 1 ELSE 0 END AS reached_login,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup AND t_login >= t_verified AND t_workspace >= t_login THEN 1 ELSE 0 END AS reached_workspace,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup AND t_login >= t_verified AND t_workspace >= t_login AND t_invite >= t_workspace THEN 1 ELSE 0 END AS reached_invite,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup AND t_login >= t_verified AND t_workspace >= t_login AND t_invite >= t_workspace AND t_project >= t_invite THEN 1 ELSE 0 END AS reached_project,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup AND t_login >= t_verified AND t_workspace >= t_login AND t_invite >= t_workspace AND t_project >= t_invite AND t_core >= t_project THEN 1 ELSE 0 END AS reached_core,
        CASE WHEN t_signup IS NOT NULL AND t_verified >= t_signup AND t_login >= t_verified AND t_workspace >= t_login AND t_invite >= t_workspace AND t_project >= t_invite AND has_paid = 1 THEN 1 ELSE 0 END AS reached_paid,
        CASE
            WHEN t_workspace IS NOT NULL AND t_signup IS NOT NULL AND t_workspace >= t_signup
            THEN EPOCH(t_workspace - t_signup) / 3600.0
        END AS hours_to_activate
    FROM user_stage_ts
),

grouped AS (
    SELECT
        CASE
            WHEN acquisition_channel IS NOT NULL THEN 'acquisition_channel'
            WHEN company_size IS NOT NULL        THEN 'company_size'
            WHEN signup_plan IS NOT NULL         THEN 'signup_plan'
            ELSE 'overall'
        END AS segment_type,
        COALESCE(acquisition_channel, company_size, signup_plan, 'all') AS segment_value,
        COUNT(*)                                                AS total_users,
        SUM(reached_signup)                                     AS signup_users,
        SUM(reached_verified)                                   AS verified_users,
        SUM(reached_login)                                      AS login_users,
        SUM(reached_workspace)                                  AS workspace_users,
        SUM(reached_invite)                                     AS invite_users,
        SUM(reached_project)                                    AS project_users,
        SUM(reached_core)                                       AS core_feature_users,
        SUM(reached_paid)                                       AS paid_users,
        ROUND(MEDIAN(hours_to_activate), 2)                     AS median_hours_to_activate,
        ROUND(AVG(hours_to_activate), 2)                        AS avg_hours_to_activate
    FROM strict_steps
    GROUP BY GROUPING SETS (
        (),
        (acquisition_channel),
        (company_size),
        (signup_plan)
    )
)

SELECT
    segment_type,
    segment_value,
    total_users,
    signup_users,
    verified_users,
    login_users,
    workspace_users,
    invite_users,
    project_users,
    core_feature_users,
    paid_users,
    ROUND(workspace_users * 1.0 / NULLIF(total_users, 0), 4)    AS signup_to_workspace_rate,
    ROUND(core_feature_users * 1.0 / NULLIF(total_users, 0), 4) AS signup_to_core_rate,
    ROUND(paid_users * 1.0 / NULLIF(total_users, 0), 4)         AS overall_paid_conversion_rate,
    median_hours_to_activate,
    avg_hours_to_activate
FROM grouped
ORDER BY
    CASE segment_type
        WHEN 'overall' THEN 1
        WHEN 'acquisition_channel' THEN 2
        WHEN 'company_size' THEN 3
        ELSE 4
    END,
    segment_value;
