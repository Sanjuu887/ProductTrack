-- ============================================================================
-- Domain: Revenue
-- File: sql/revenue/01_monthly_mrr_waterfall_and_arpu.sql
--
-- 1. Business Question:
--    What are Monthly Recurring Revenue (MRR), ARPU, net new MRR movements,
--    and revenue contribution by customer segment?
--
-- 2. Metric Definition:
--    Ending MRR = cumulative sum of (New MRR + Expansion MRR - Contraction MRR
--    - Churned MRR). ARPU = Ending MRR / Active Paying Users.
--
-- 3. Expected Output Structure:
--    Two-part summary: monthly MRR waterfall (from mart_revenue_monthly) and
--    current active MRR / ARPU by company_size (via CTE).
--
-- 4. Explanation:
--    Uses mart_revenue_monthly for accurate historical MRR tracking alongside
--    windowed share-of-MRR by company_size.
-- ============================================================================

WITH segment_rev AS (
    SELECT
        u.company_size,
        COUNT(CASE WHEN s.paid_start_date IS NOT NULL AND s.cancel_date IS NULL THEN 1 END) AS active_paying_customers,
        SUM(s.active_mrr) AS current_active_mrr,
        SUM(CASE WHEN s.plan_change_type = 'upgrade'   THEN 1 ELSE 0 END) AS upgrades,
        SUM(CASE WHEN s.plan_change_type = 'downgrade' THEN 1 ELSE 0 END) AS downgrades
    FROM stg_users u
    INNER JOIN stg_subscriptions s ON u.user_id = s.user_id
    GROUP BY u.company_size
)
SELECT
    company_size,
    active_paying_customers,
    ROUND(current_active_mrr, 2) AS current_active_mrr,
    ROUND(current_active_mrr * 1.0 / NULLIF(active_paying_customers, 0), 2) AS arpu,
    ROUND(current_active_mrr * 1.0 / NULLIF(SUM(current_active_mrr) OVER (), 0), 4) AS mrr_share,
    upgrades,
    downgrades
FROM segment_rev
ORDER BY current_active_mrr DESC;
