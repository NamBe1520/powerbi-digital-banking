-- ============================================================================
-- TPBank Digital Banking Analytics - Star Schema & Data Quality Pipeline
-- Compatible with SQLite (local warehouse) & easily adaptable to BigQuery/DuckDB
-- ============================================================================

-- 1. CLEANED DIMENSIONS
DROP TABLE IF EXISTS dim_customers;
CREATE TABLE dim_customers AS
WITH deduplicated AS (
    SELECT
        customer_id,
        full_name,
        gender,
        CAST(birth_year AS INTEGER) AS raw_birth_year,
        age_group,
        TRIM(city) AS city_trimmed,
        occupation_segment,
        NULLIF(TRIM(monthly_income_tier), '') AS monthly_income_tier,
        acquisition_channel,
        DATE(onboarding_date) AS onboarding_date,
        STRFTIME('%Y-%m', onboarding_date) AS cohort_month,
        kyc_status,
        NULLIF(TRIM(referral_code_used), '') AS referral_code_used,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY onboarding_date ASC) AS rn
    FROM raw_customers
)
SELECT
    customer_id,
    full_name,
    gender,
    CASE
        WHEN raw_birth_year BETWEEN 1940 AND 2008 THEN raw_birth_year
        ELSE NULL
    END AS birth_year,
    age_group,
    CASE
        WHEN city_trimmed IN ('TP HCM', 'TP. HCM', 'Ho Chi Minh') THEN 'TP.HCM'
        ELSE city_trimmed
    END AS city,
    occupation_segment,
    COALESCE(monthly_income_tier, 'Unknown') AS monthly_income_tier,
    acquisition_channel,
    onboarding_date,
    cohort_month,
    kyc_status,
    referral_code_used
FROM deduplicated
WHERE rn = 1;

CREATE INDEX IF NOT EXISTS idx_dim_cust_id ON dim_customers(customer_id);
CREATE INDEX IF NOT EXISTS idx_dim_cust_cohort ON dim_customers(cohort_month, acquisition_channel);


DROP TABLE IF EXISTS dim_campaigns;
CREATE TABLE dim_campaigns AS
SELECT
    campaign_id,
    campaign_name,
    campaign_type,
    target_segment,
    channel,
    DATE(start_date) AS start_date,
    DATE(end_date) AS end_date,
    CAST(budget_vnd AS INTEGER) AS budget_vnd,
    CAST(reward_per_user_vnd AS INTEGER) AS reward_per_user_vnd
FROM raw_campaigns;


DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date AS
WITH RECURSIVE dates(d) AS (
    SELECT DATE('2025-07-01')
    UNION ALL
    SELECT DATE(d, '+1 day')
    FROM dates
    WHERE d < DATE('2026-12-31')
)
SELECT
    d AS date_key,
    CAST(STRFTIME('%Y', d) AS INTEGER) AS year,
    CAST(STRFTIME('%m', d) AS INTEGER) AS month,
    STRFTIME('%Y-%m', d) AS year_month,
    'Q' || ((CAST(STRFTIME('%m', d) AS INTEGER) - 1) / 3 + 1) AS quarter,
    CAST(STRFTIME('%w', d) AS INTEGER) AS day_of_week, -- 0=Sunday
    CASE WHEN CAST(STRFTIME('%w', d) AS INTEGER) IN (0, 6) THEN 1 ELSE 0 END AS is_weekend
FROM dates;

CREATE INDEX IF NOT EXISTS idx_dim_date_key ON dim_date(date_key);


-- 2. FACT TABLES
DROP TABLE IF EXISTS fact_transactions;
CREATE TABLE fact_transactions AS
SELECT
    t.transaction_id,
    t.customer_id,
    DATE(t.transaction_timestamp) AS date_key,
    t.transaction_timestamp,
    STRFTIME('%Y-%m', t.transaction_timestamp) AS txn_month,
    t.transaction_type,
    t.merchant_category,
    CAST(t.amount_vnd AS INTEGER) AS amount_vnd,
    CAST(t.fee_vnd AS INTEGER) AS fee_vnd,
    CAST(t.cashback_vnd AS INTEGER) AS cashback_vnd,
    -- Interchange/NIM proxy for digital payments (~0.4% for QR/Bill, fee for Card)
    CASE
        WHEN t.status = 'SUCCESS' AND t.transaction_type IN ('QR_PAYMENT', 'BILL_PAYMENT')
            THEN CAST(ROUND(t.amount_vnd * 0.004) AS INTEGER) + CAST(t.fee_vnd AS INTEGER)
        WHEN t.status = 'SUCCESS'
            THEN CAST(t.fee_vnd AS INTEGER)
        ELSE 0
    END AS gross_txn_revenue_vnd,
    t.channel,
    t.status,
    CASE WHEN CAST(t.amount_vnd AS INTEGER) <= 0 THEN 1 ELSE 0 END AS is_amount_anomaly
FROM raw_transactions t
WHERE CAST(t.amount_vnd AS INTEGER) > 0; -- Filter out negative amount anomalies into clean fact table

CREATE INDEX IF NOT EXISTS idx_fact_txn_cust ON fact_transactions(customer_id, date_key);
CREATE INDEX IF NOT EXISTS idx_fact_txn_date ON fact_transactions(date_key, transaction_type, status);


DROP TABLE IF EXISTS fact_app_events;
CREATE TABLE fact_app_events AS
SELECT
    event_id,
    customer_id,
    DATE(event_timestamp) AS date_key,
    event_timestamp,
    event_name,
    device_os,
    app_version,
    CAST(session_duration_sec AS INTEGER) AS session_duration_sec
FROM raw_app_events;

CREATE INDEX IF NOT EXISTS idx_fact_evt_cust ON fact_app_events(customer_id, event_name);


DROP TABLE IF EXISTS fact_product_holdings;
CREATE TABLE fact_product_holdings AS
SELECT
    holding_id,
    customer_id,
    product_type,
    DATE(open_date) AS open_date,
    NULLIF(close_date, '') AS close_date,
    status,
    CAST(current_balance_vnd AS INTEGER) AS current_balance_vnd,
    CAST(credit_limit_vnd AS INTEGER) AS credit_limit_vnd,
    CAST(interest_spread_annual_pct AS REAL) AS interest_spread_annual_pct,
    -- Estimated annual NII (Net Interest Income) from product balance
    CAST(ROUND(CAST(current_balance_vnd AS REAL) * (CAST(interest_spread_annual_pct AS REAL) / 100.0)) AS INTEGER) AS est_annual_nii_vnd
FROM raw_products_holdings;

CREATE INDEX IF NOT EXISTS idx_fact_hold_cust ON fact_product_holdings(customer_id, product_type);


DROP TABLE IF EXISTS fact_campaign_touches;
CREATE TABLE fact_campaign_touches AS
SELECT
    touch_id,
    customer_id,
    campaign_id,
    DATE(touch_date) AS date_key,
    status,
    CAST(reward_amount_vnd AS INTEGER) AS reward_amount_vnd
FROM raw_campaign_touches;

CREATE INDEX IF NOT EXISTS idx_fact_touch_cust ON fact_campaign_touches(customer_id, campaign_id);


DROP TABLE IF EXISTS fact_support_tickets;
CREATE TABLE fact_support_tickets AS
SELECT
    ticket_id,
    customer_id,
    DATE(created_at) AS date_key,
    created_at,
    category,
    channel,
    CAST(resolution_hours AS REAL) AS resolution_hours,
    CAST(csat_score AS INTEGER) AS csat_score
FROM raw_customer_support_tickets;


-- 3. CUSTOMER 360 MART (Pre-aggregated Analytical Table for BI & AI Semantic Layer)
DROP TABLE IF EXISTS mart_customer_360;
CREATE TABLE mart_customer_360 AS
WITH txn_agg AS (
    SELECT
        t.customer_id,
        COUNT(CASE WHEN t.status = 'SUCCESS' THEN 1 END) AS total_success_txns,
        COUNT(CASE WHEN t.status = 'FAILED' THEN 1 END) AS total_failed_txns,
        COALESCE(SUM(CASE WHEN t.status = 'SUCCESS' THEN t.amount_vnd ELSE 0 END), 0) AS total_gmv_vnd,
        COALESCE(SUM(t.gross_txn_revenue_vnd), 0) AS total_txn_revenue_vnd,
        COALESCE(SUM(t.cashback_vnd), 0) AS total_txn_cashback_vnd,
        MIN(CASE WHEN t.status = 'SUCCESS' THEN t.date_key END) AS first_txn_date,
        MAX(CASE WHEN t.status = 'SUCCESS' THEN t.date_key END) AS last_txn_date,
        -- Early 14-day activation (Aha! Moment indicator: >= 3 QR/Bill txns in first 14 days)
        COUNT(CASE
            WHEN t.status = 'SUCCESS'
             AND t.transaction_type IN ('QR_PAYMENT', 'BILL_PAYMENT')
             AND JULIANDAY(t.date_key) - JULIANDAY(c.onboarding_date) BETWEEN 0 AND 14
            THEN 1
        END) AS early_14d_qr_bill_txns
    FROM fact_transactions t
    JOIN dim_customers c ON t.customer_id = c.customer_id
    GROUP BY t.customer_id
),
holding_agg AS (
    SELECT
        customer_id,
        COUNT(DISTINCT CASE WHEN status = 'ACTIVE' THEN product_type END) AS active_product_count,
        MAX(CASE WHEN product_type = 'CREDIT_CARD' AND status = 'ACTIVE' THEN 1 ELSE 0 END) AS has_credit_card,
        MAX(CASE WHEN product_type = 'ONLINE_SAVINGS' AND status = 'ACTIVE' THEN 1 ELSE 0 END) AS has_online_savings,
        MAX(CASE WHEN product_type = 'CONSUMER_LOAN' AND status = 'ACTIVE' THEN 1 ELSE 0 END) AS has_consumer_loan,
        COALESCE(SUM(current_balance_vnd), 0) AS total_aum_balance_vnd,
        COALESCE(SUM(est_annual_nii_vnd), 0) AS est_annual_nii_vnd
    FROM fact_product_holdings
    GROUP BY customer_id
),
promo_agg AS (
    SELECT
        customer_id,
        COALESCE(SUM(reward_amount_vnd), 0) AS total_campaign_reward_vnd,
        COUNT(CASE WHEN status = 'Rewarded' THEN 1 END) AS campaigns_rewarded_cnt
    FROM fact_campaign_touches
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.full_name,
    c.gender,
    c.age_group,
    c.city,
    c.occupation_segment,
    c.monthly_income_tier,
    c.acquisition_channel,
    c.onboarding_date,
    c.cohort_month,
    c.kyc_status,
    COALESCE(ta.total_success_txns, 0) AS total_success_txns,
    COALESCE(ta.total_failed_txns, 0) AS total_failed_txns,
    COALESCE(ta.total_gmv_vnd, 0) AS total_gmv_vnd,
    COALESCE(ta.total_txn_revenue_vnd, 0) AS total_txn_revenue_vnd,
    COALESCE(ta.total_txn_cashback_vnd, 0) AS total_txn_cashback_vnd,
    ta.first_txn_date,
    ta.last_txn_date,
    COALESCE(CAST(JULIANDAY('2026-11-30') - JULIANDAY(ta.last_txn_date) AS INTEGER), 999) AS recency_days,
    COALESCE(ta.early_14d_qr_bill_txns, 0) AS early_14d_qr_bill_txns,
    CASE WHEN COALESCE(ta.early_14d_qr_bill_txns, 0) >= 3 THEN 1 ELSE 0 END AS hit_aha_moment,
    COALESCE(ha.active_product_count, 0) AS active_product_count,
    COALESCE(ha.has_credit_card, 0) AS has_credit_card,
    COALESCE(ha.has_online_savings, 0) AS has_online_savings,
    COALESCE(ha.has_consumer_loan, 0) AS has_consumer_loan,
    COALESCE(ha.total_aum_balance_vnd, 0) AS total_aum_balance_vnd,
    COALESCE(ha.est_annual_nii_vnd, 0) AS est_annual_nii_vnd,
    COALESCE(pa.total_campaign_reward_vnd, 0) AS total_campaign_reward_vnd,
    COALESCE(pa.campaigns_rewarded_cnt, 0) AS campaigns_rewarded_cnt,
    -- Net Customer Value (Txn Revenue + Est Annual NII - Total Cashback & Promo Cost)
    (COALESCE(ta.total_txn_revenue_vnd, 0) + COALESCE(ha.est_annual_nii_vnd, 0)
     - COALESCE(ta.total_txn_cashback_vnd, 0) - COALESCE(pa.total_campaign_reward_vnd, 0)) AS net_ltv_proxy_vnd,
    -- Behavioral Segment
    CASE
        WHEN c.kyc_status != 'Verified' THEN 'Unverified / Drop-off'
        WHEN COALESCE(ta.total_success_txns, 0) <= 1 THEN 'Dormant'
        WHEN COALESCE(pa.total_campaign_reward_vnd, 0) + COALESCE(ta.total_txn_cashback_vnd, 0) > COALESCE(ta.total_txn_revenue_vnd, 0) + COALESCE(ha.est_annual_nii_vnd, 0)
             AND COALESCE(CAST(JULIANDAY('2026-11-30') - JULIANDAY(ta.last_txn_date) AS INTEGER), 999) > 60
             THEN 'Voucher Hunter (Negative ROI)'
        WHEN COALESCE(ha.active_product_count, 0) >= 2 AND COALESCE(ta.total_success_txns, 0) >= 15
             THEN 'Core High-LTV Champion'
        WHEN COALESCE(CAST(JULIANDAY('2026-11-30') - JULIANDAY(ta.last_txn_date) AS INTEGER), 999) > 60
             THEN 'At-Risk / Churned'
        ELSE 'Regular Active'
    END AS customer_segment
FROM dim_customers c
LEFT JOIN txn_agg ta ON c.customer_id = ta.customer_id
LEFT JOIN holding_agg ha ON c.customer_id = ha.customer_id
LEFT JOIN promo_agg pa ON c.customer_id = pa.customer_id;

CREATE INDEX IF NOT EXISTS idx_mart_c360_seg ON mart_customer_360(customer_segment, acquisition_channel);
