-- ============================================================================
-- TPBank Digital Banking Analytics - Key Business Insight Queries
-- ============================================================================

-- Q1. ONBOARDING FUNNEL & CHANNEL QUALITY (Acquisition vs. Activation vs. LTV)
SELECT
    acquisition_channel,
    COUNT(*) AS total_users,
    SUM(CASE WHEN kyc_status = 'Verified' THEN 1 ELSE 0 END) AS kyc_verified_users,
    ROUND(100.0 * SUM(CASE WHEN kyc_status = 'Verified' THEN 1 ELSE 0 END) / COUNT(*), 2) AS kyc_pass_rate_pct,
    SUM(CASE WHEN total_success_txns >= 1 THEN 1 ELSE 0 END) AS activated_users,
    ROUND(100.0 * SUM(CASE WHEN total_success_txns >= 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS activation_rate_pct,
    ROUND(AVG(net_ltv_proxy_vnd), 0) AS avg_net_ltv_vnd,
    ROUND(100.0 * SUM(has_credit_card) / COUNT(*), 2) AS credit_card_penetration_pct
FROM mart_customer_360
GROUP BY acquisition_channel
ORDER BY avg_net_ltv_vnd DESC;


-- Q2. "AHA! MOMENT" ANALYSIS (>=3 QR/Bill txns within first 14 days vs others)
SELECT
    hit_aha_moment,
    COUNT(*) AS user_count,
    ROUND(100.0 * SUM(CASE WHEN recency_days <= 60 THEN 1 ELSE 0 END) / COUNT(*), 2) AS active_last_60d_pct,
    ROUND(100.0 * SUM(has_credit_card) / COUNT(*), 2) AS credit_card_rate_pct,
    ROUND(100.0 * SUM(has_online_savings) / COUNT(*), 2) AS savings_rate_pct,
    ROUND(AVG(total_success_txns), 1) AS avg_lifetime_txns,
    ROUND(AVG(net_ltv_proxy_vnd), 0) AS avg_net_ltv_vnd
FROM mart_customer_360
WHERE kyc_status = 'Verified'
GROUP BY hit_aha_moment;


-- Q3. CUSTOMER SEGMENTATION & UNIT ECONOMICS (Spot the Voucher Hunters!)
SELECT
    customer_segment,
    COUNT(*) AS users,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM mart_customer_360), 2) AS user_share_pct,
    ROUND(SUM(total_txn_revenue_vnd + est_annual_nii_vnd) / 1e9, 2) AS gross_revenue_bn_vnd,
    ROUND(SUM(total_txn_cashback_vnd + total_campaign_reward_vnd) / 1e9, 2) AS promo_cost_bn_vnd,
    ROUND(SUM(net_ltv_proxy_vnd) / 1e9, 2) AS net_ltv_bn_vnd,
    ROUND(AVG(net_ltv_proxy_vnd), 0) AS avg_net_ltv_vnd
FROM mart_customer_360
GROUP BY customer_segment
ORDER BY net_ltv_bn_vnd DESC;


-- Q4. CAMPAIGN ROI & VOUCHER-HUNTER EXPOSURE
SELECT
    c.campaign_id,
    c.campaign_name,
    c.campaign_type,
    COUNT(DISTINCT ct.customer_id) AS reached_users,
    SUM(CASE WHEN ct.status = 'Rewarded' THEN 1 ELSE 0 END) AS rewarded_users,
    ROUND(SUM(ct.reward_amount_vnd) / 1e6, 1) AS reward_spent_m_vnd,
    ROUND(100.0 * SUM(CASE WHEN m.customer_segment = 'Voucher Hunter (Negative ROI)' THEN 1 ELSE 0 END) / COUNT(*), 2) AS voucher_hunter_share_pct,
    ROUND(AVG(m.net_ltv_proxy_vnd), 0) AS avg_participant_net_ltv_vnd
FROM fact_campaign_touches ct
JOIN dim_campaigns c ON ct.campaign_id = c.campaign_id
JOIN mart_customer_360 m ON ct.customer_id = m.customer_id
GROUP BY c.campaign_id, c.campaign_name, c.campaign_type
ORDER BY voucher_hunter_share_pct DESC;


-- Q5. COHORT RETENTION MATRIX (Monthly Retention Rate from Cohort Month)
WITH verified_cohort AS (
    SELECT customer_id, cohort_month
    FROM dim_customers
    WHERE kyc_status = 'Verified'
      AND cohort_month >= '2025-10'
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_users
    FROM verified_cohort
    GROUP BY cohort_month
),
user_activity AS (
    SELECT DISTINCT
        vc.cohort_month,
        vc.customer_id,
        (CAST(STRFTIME('%Y', t.date_key) AS INTEGER) - CAST(SUBSTR(vc.cohort_month, 1, 4) AS INTEGER)) * 12
        + (CAST(STRFTIME('%m', t.date_key) AS INTEGER) - CAST(SUBSTR(vc.cohort_month, 6, 2) AS INTEGER)) AS month_number
    FROM verified_cohort vc
    JOIN fact_transactions t ON vc.customer_id = t.customer_id
    WHERE t.status = 'SUCCESS'
)
SELECT
    ua.cohort_month,
    cs.cohort_users,
    ua.month_number,
    COUNT(DISTINCT ua.customer_id) AS active_users,
    ROUND(100.0 * COUNT(DISTINCT ua.customer_id) / cs.cohort_users, 2) AS retention_pct
FROM user_activity ua
JOIN cohort_size cs ON ua.cohort_month = cs.cohort_month
WHERE ua.month_number BETWEEN 0 AND 6
GROUP BY ua.cohort_month, cs.cohort_users, ua.month_number
ORDER BY ua.cohort_month, ua.month_number;


-- Q6. OPERATIONAL FRICTION DETECTION (Detecting Q3 2026 Bill Payment Failure Spike)
SELECT
    txn_month,
    transaction_type,
    COUNT(*) AS total_txns,
    SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_txns,
    ROUND(100.0 * SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failure_rate_pct
FROM fact_transactions
WHERE transaction_type IN ('QR_PAYMENT', 'BILL_PAYMENT', 'TRANSFER_P2P')
  AND txn_month >= '2026-05'
GROUP BY txn_month, transaction_type
ORDER BY txn_month, failure_rate_pct DESC;
