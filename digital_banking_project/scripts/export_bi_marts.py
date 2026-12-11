"""
Runs the business analysis SQL queries against tpbank_dwh.db, prints executive insights,
and exports BI-ready mart CSV files for Power BI / Looker Studio.
"""

import csv
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "warehouse", "tpbank_dwh.db")
MARTS_DIR = os.path.join(BASE_DIR, "data", "marts")
SQL_PATH = os.path.join(BASE_DIR, "sql", "02_business_analysis_queries.sql")

os.makedirs(MARTS_DIR, exist_ok=True)


def print_table(title, cols, rows, limit=20):
    print(f"\n--- {title} ---")
    if not rows:
        print("(no rows)")
        return
    widths = [max(len(str(c)), max((len(str(r[i])) for r in rows[:limit]), default=0)) for i, c in enumerate(cols)]
    header = " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cols))
    print(header)
    print("-" * len(header))
    for r in rows[:limit]:
        print(" | ".join(str(r[i]).ljust(widths[i]) for i in range(len(cols))))


def export_query_to_csv(conn, sql, out_filename):
    cur = conn.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    out_path = os.path.join(MARTS_DIR, out_filename)
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    return out_path, len(rows)


def main():
    conn = sqlite3.connect(DB_PATH)

    with open(SQL_PATH, "r", encoding="utf-8") as f:
        raw_sql = f.read()

    # Split statements cleanly by semicolon
    statements = [s.strip() for s in raw_sql.split(";") if s.strip() and not all(line.strip().startswith("--") or not line.strip() for line in s.splitlines())]

    titles = [
        "Q1. ONBOARDING FUNNEL & CHANNEL QUALITY",
        "Q2. AHA! MOMENT RETENTION & CROSS-SELL LIFT",
        "Q3. CUSTOMER SEGMENTATION & UNIT ECONOMICS",
        "Q4. CAMPAIGN ROI & VOUCHER-HUNTER EXPOSURE",
        "Q5. COHORT RETENTION SAMPLE",
        "Q6. OPERATIONAL FRICTION (FAILURE RATE BY MONTH)",
    ]

    for idx, stmt in enumerate(statements):
        cur = conn.execute(stmt)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        title = titles[idx] if idx < len(titles) else f"Query {idx+1}"
        print_table(title, cols, rows, limit=18)

    # Export BI Marts
    print("\n=== EXPORTING BI MARTS FOR POWER BI / LOOKER STUDIO ===")
    exports = [
        ("SELECT * FROM mart_customer_360;", "mart_customer_360.csv"),
        (
            """
            SELECT
                t.txn_month,
                c.acquisition_channel,
                t.transaction_type,
                t.channel AS txn_channel,
                t.status,
                COUNT(*) AS txn_count,
                COUNT(DISTINCT t.customer_id) AS active_users,
                SUM(t.amount_vnd) AS total_amount_vnd,
                SUM(t.gross_txn_revenue_vnd) AS gross_txn_revenue_vnd,
                SUM(t.cashback_vnd) AS total_cashback_vnd
            FROM fact_transactions t
            JOIN dim_customers c ON t.customer_id = c.customer_id
            GROUP BY 1, 2, 3, 4, 5
            """,
            "mart_monthly_txn_summary.csv",
        ),
        (statements[4], "mart_cohort_retention.csv"),
        (statements[3], "mart_campaign_performance.csv"),
        (
            """
            SELECT DISTINCT
                acquisition_channel,
                CASE acquisition_channel
                    WHEN 'LiveBank 24/7' THEN 'Physical-Digital Hybrid'
                    WHEN 'eKYC App' THEN 'Organic Digital'
                    WHEN 'Referral' THEN 'Viral / Referral'
                    WHEN 'Partner Merchant QR' THEN 'Ecosystem Partner'
                    ELSE 'Paid Performance'
                END AS channel_group
            FROM dim_customers
            ORDER BY acquisition_channel;
            """,
            "dim_channel.csv",
        ),
        (
            """
            SELECT DISTINCT
                year_month,
                year,
                month,
                quarter
            FROM dim_date
            WHERE year_month <= '2026-11'
            ORDER BY year_month;
            """,
            "dim_month.csv",
        ),
        (
            """
            WITH evt_flags AS (
                SELECT
                    customer_id,
                    MAX(CASE WHEN event_name = 'app_open' THEN 1 ELSE 0 END) AS has_app_open,
                    MAX(CASE WHEN event_name = 'ekyc_start' THEN 1 ELSE 0 END) AS has_ekyc_start,
                    MAX(CASE WHEN event_name = 'ekyc_complete' THEN 1 ELSE 0 END) AS has_ekyc_complete
                FROM fact_app_events
                GROUP BY customer_id
            ),
            base AS (
                SELECT
                    m.acquisition_channel,
                    COUNT(*) AS step1_app_open,
                    SUM(COALESCE(e.has_ekyc_start, 0)) AS step2_ekyc_start,
                    SUM(CASE WHEN m.kyc_status = 'Verified' THEN 1 ELSE 0 END) AS step3_kyc_verified,
                    SUM(CASE WHEN m.total_success_txns >= 1 THEN 1 ELSE 0 END) AS step4_first_txn,
                    SUM(m.hit_aha_moment) AS step5_aha_moment,
                    SUM(CASE WHEN m.has_credit_card = 1 OR m.has_online_savings = 1 OR m.has_consumer_loan = 1 THEN 1 ELSE 0 END) AS step6_cross_sell
                FROM mart_customer_360 m
                LEFT JOIN evt_flags e ON m.customer_id = e.customer_id
                GROUP BY m.acquisition_channel
            )
            SELECT acquisition_channel, 1 AS step_order, '1. App Open' AS funnel_step, step1_app_open AS users FROM base
            UNION ALL
            SELECT acquisition_channel, 2, '2. eKYC Start', step2_ekyc_start FROM base
            UNION ALL
            SELECT acquisition_channel, 3, '3. KYC Verified', step3_kyc_verified FROM base
            UNION ALL
            SELECT acquisition_channel, 4, '4. First Transaction', step4_first_txn FROM base
            UNION ALL
            SELECT acquisition_channel, 5, '5. Hit Aha! (>=3 QR/Bill 14d)', step5_aha_moment FROM base
            UNION ALL
            SELECT acquisition_channel, 6, '6. Cross-Sell Product', step6_cross_sell FROM base
            ORDER BY acquisition_channel, step_order;
            """,
            "mart_onboarding_funnel.csv",
        ),
    ]

    for sql, fname in exports:
        path, cnt = export_query_to_csv(conn, sql, fname)
        print(f"  Exported {fname}: {cnt:,} rows")

    conn.close()


if __name__ == "__main__":
    main()
