// ============================================================================
// POWER QUERY (M) SCRIPTS - TPBank Digital Banking Analytics
// Cach dung:
//   1. Mo Power BI Desktop -> Home -> Transform data (Power Query Editor).
//   2. Tao Parameter ten la `pMartsFolder` (Text):
//      D:\TTQT\TTQT\tpbank_digital_banking_project\data\marts\
//   3. Hoac dung Get Data -> Text/CSV chon tung file (don gian nhat),
//      roi chi can kiem tra Data Type & Sort theo goi y ben duoi.
// ============================================================================

// --- [Query 1] dim_channel ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "dim_channel.csv"), [Delimiter=",", Columns=2, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"acquisition_channel", type text},
        {"channel_group", type text}
    })
in
    ChangedType;

// --- [Query 2] dim_month ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "dim_month.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"year_month", type text},
        {"year", Int64.Type},
        {"month", Int64.Type},
        {"quarter", type text}
    })
in
    ChangedType;

// --- [Query 3] mart_customer_360 ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "mart_customer_360.csv"), [Delimiter=",", Columns=31, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"customer_id", type text},
        {"full_name", type text},
        {"gender", type text},
        {"age_group", type text},
        {"city", type text},
        {"occupation_segment", type text},
        {"monthly_income_tier", type text},
        {"acquisition_channel", type text},
        {"onboarding_date", type date},
        {"cohort_month", type text},
        {"kyc_status", type text},
        {"total_success_txns", Int64.Type},
        {"total_failed_txns", Int64.Type},
        {"total_gmv_vnd", Int64.Type},
        {"total_txn_revenue_vnd", Int64.Type},
        {"total_txn_cashback_vnd", Int64.Type},
        {"first_txn_date", type date},
        {"last_txn_date", type date},
        {"recency_days", Int64.Type},
        {"early_14d_qr_bill_txns", Int64.Type},
        {"hit_aha_moment", Int64.Type},
        {"active_product_count", Int64.Type},
        {"has_credit_card", Int64.Type},
        {"has_online_savings", Int64.Type},
        {"has_consumer_loan", Int64.Type},
        {"total_aum_balance_vnd", Int64.Type},
        {"est_annual_nii_vnd", Int64.Type},
        {"total_campaign_reward_vnd", Int64.Type},
        {"campaigns_rewarded_cnt", Int64.Type},
        {"net_ltv_proxy_vnd", Int64.Type},
        {"customer_segment", type text}
    }),
    // Them cot nhan than thien cho Aha! Moment de hien thi tren Chart
    AddAhaLabel = Table.AddColumn(ChangedType, "Aha_Status_Label", each if [hit_aha_moment] = 1 then "Hit Aha! (>=3 QR/Bill 14d)" else "Below Aha! (<3 txns)", type text)
in
    AddAhaLabel;

// --- [Query 4] mart_monthly_txn_summary ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "mart_monthly_txn_summary.csv"), [Delimiter=",", Columns=10, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"txn_month", type text},
        {"acquisition_channel", type text},
        {"transaction_type", type text},
        {"txn_channel", type text},
        {"status", type text},
        {"txn_count", Int64.Type},
        {"active_users", Int64.Type},
        {"total_amount_vnd", Int64.Type},
        {"gross_txn_revenue_vnd", Int64.Type},
        {"total_cashback_vnd", Int64.Type}
    })
in
    ChangedType;

// --- [Query 5] mart_onboarding_funnel ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "mart_onboarding_funnel.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"acquisition_channel", type text},
        {"step_order", Int64.Type},
        {"funnel_step", type text},
        {"users", Int64.Type}
    })
in
    ChangedType;

// --- [Query 6] mart_cohort_retention ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "mart_cohort_retention.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"cohort_month", type text},
        {"cohort_users", Int64.Type},
        {"month_number", Int64.Type},
        {"active_users", Int64.Type},
        {"retention_pct", type number}
    }),
    // Them cot M0, M1... de ve Matrix dep hon
    AddMonthLabel = Table.AddColumn(ChangedType, "MOB_Label", each "M" & Text.From([month_number]), type text)
in
    AddMonthLabel;

// --- [Query 7] mart_campaign_performance ---
let
    Source = Csv.Document(File.Contents(pMartsFolder & "mart_campaign_performance.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedType = Table.TransformColumnTypes(PromotedHeaders, {
        {"campaign_id", type text},
        {"campaign_name", type text},
        {"campaign_type", type text},
        {"reached_users", Int64.Type},
        {"rewarded_users", Int64.Type},
        {"reward_spent_m_vnd", type number},
        {"voucher_hunter_share_pct", type number},
        {"avg_participant_net_ltv_vnd", type number}
    })
in
    ChangedType;
