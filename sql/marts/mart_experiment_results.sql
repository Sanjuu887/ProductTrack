CREATE OR REPLACE TABLE mart_experiment_results AS
WITH exp_outcomes AS (
    SELECT
        ex.user_id,
        ex.experiment_name,
        ex.variant,
        u.acquisition_channel,
        MAX(CASE
            WHEN e.event_name = 'workspace_created'
             AND e.event_ts >= ex.assigned_ts
             AND e.event_ts <= ex.assigned_ts + INTERVAL 7 DAY
            THEN 1 ELSE 0
        END) AS activated_7d,
        MAX(CASE
            WHEN e.event_name = 'first_project'
             AND e.event_ts >= ex.assigned_ts
             AND e.event_ts <= ex.assigned_ts + INTERVAL 14 DAY
            THEN 1 ELSE 0
        END) AS reached_project_14d,
        MAX(CASE
            WHEN s.paid_start_date IS NOT NULL
            THEN 1 ELSE 0
        END) AS converted_paid
    FROM stg_experiments ex
    INNER JOIN stg_users u        ON ex.user_id = u.user_id
    LEFT JOIN stg_events e        ON ex.user_id = e.user_id
    LEFT JOIN stg_subscriptions s ON ex.user_id = s.user_id
    GROUP BY ex.user_id, ex.experiment_name, ex.variant, u.acquisition_channel
)

SELECT
    experiment_name,
    COALESCE(acquisition_channel, 'all') AS acquisition_channel,
    variant,
    COUNT(*)                  AS users,
    SUM(activated_7d)         AS activated_users,
    SUM(reached_project_14d)  AS project_users,
    SUM(converted_paid)       AS paid_users,
    ROUND(SUM(activated_7d) * 1.0 / COUNT(*), 4)        AS activation_rate,
    ROUND(SUM(reached_project_14d) * 1.0 / COUNT(*), 4) AS project_rate,
    ROUND(SUM(converted_paid) * 1.0 / COUNT(*), 4)      AS paid_conversion_rate
FROM exp_outcomes
GROUP BY GROUPING SETS (
    (experiment_name, variant),
    (experiment_name, acquisition_channel, variant)
)
ORDER BY experiment_name, acquisition_channel, variant;
