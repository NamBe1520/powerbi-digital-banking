"""
Verified AI Analyst (Text-to-SQL with Guardrails & Sanity Verification Layer)
Demonstrates TPBank JD requirement:
  "Ứng dụng Generative AI vào phân tích dữ liệu & có tư duy kiểm chứng kết quả do AI tạo ra."

Works out-of-the-box in two modes:
1. Live Gemini API mode: set environment variable GEMINI_API_KEY=<your_key>
2. Built-in Offline Demo mode (zero API key required) to test the full verification pipeline.

Usage:
  python app/verified_ai_analyst.py --demo
  python app/verified_ai_analyst.py --ask "Kênh thu hút nào có Net LTV cao nhất?"
  python app/verified_ai_analyst.py   (interactive mode)
"""

import argparse
import json
import os
import re
import sqlite3
import urllib.error
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "warehouse", "tpbank_dwh.db")

SCHEMA_CONTEXT = """
Governed Star Schema Tables (SQLite):
1. mart_customer_360 (
     customer_id, gender, age_group, city, occupation_segment, monthly_income_tier,
     acquisition_channel, onboarding_date, cohort_month, kyc_status,
     total_success_txns, total_failed_txns, total_gmv_vnd, total_txn_revenue_vnd,
     total_txn_cashback_vnd, recency_days, early_14d_qr_bill_txns, hit_aha_moment (0/1),
     active_product_count, has_credit_card (0/1), has_online_savings (0/1), has_consumer_loan (0/1),
     total_aum_balance_vnd, est_annual_nii_vnd, total_campaign_reward_vnd,
     net_ltv_proxy_vnd, customer_segment
   )
2. fact_transactions (
     transaction_id, customer_id, date_key, txn_month, transaction_type,
     merchant_category, amount_vnd, fee_vnd, cashback_vnd, gross_txn_revenue_vnd,
     channel, status ('SUCCESS', 'FAILED', 'REVERSED')
   )
3. dim_campaigns (campaign_id, campaign_name, campaign_type, target_segment, channel, budget_vnd, reward_per_user_vnd)
4. fact_campaign_touches (touch_id, customer_id, campaign_id, date_key, status, reward_amount_vnd)
5. fact_support_tickets (ticket_id, customer_id, date_key, category, channel, resolution_hours, csat_score)

Golden Business Rules:
- Always query governed mart_/dim_/fact_ tables (NEVER raw_* tables).
- For GMV/Revenue/Active Counts on fact_transactions, ALWAYS filter status = 'SUCCESS' unless analyzing failures.
- Select only read-only SQL (SELECT / WITH).
"""

OFFLINE_DEMO_CASES = {
    "1": {
        "question": "Kênh thu hút nào mang lại Net LTV và tỷ lệ mở thẻ tín dụng cao nhất?",
        "sql": """
SELECT
    acquisition_channel,
    COUNT(*) AS users,
    ROUND(AVG(net_ltv_proxy_vnd), 0) AS avg_net_ltv_vnd,
    ROUND(100.0 * SUM(has_credit_card) / COUNT(*), 2) AS credit_card_pct
FROM mart_customer_360
WHERE kyc_status = 'Verified'
GROUP BY acquisition_channel
ORDER BY avg_net_ltv_vnd DESC;
""".strip(),
    },
    "2": {
        "question": "Nhóm Voucher Hunter gây lỗ bao nhiêu tiền khuyến mãi và chiếm tỷ trọng thế nào?",
        "sql": """
SELECT
    customer_segment,
    COUNT(*) AS users,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM mart_customer_360), 2) AS share_pct,
    ROUND(SUM(total_txn_cashback_vnd + total_campaign_reward_vnd) / 1e6, 1) AS promo_cost_m_vnd,
    ROUND(SUM(net_ltv_proxy_vnd) / 1e6, 1) AS net_ltv_m_vnd
FROM mart_customer_360
GROUP BY customer_segment
ORDER BY net_ltv_m_vnd ASC;
""".strip(),
    },
    "3": {
        "question": "[AI Mistake Simulation] Tính tổng GMV thanh toán hóa đơn theo tháng (giả lập AI quên lọc status='SUCCESS')",
        "sql": """
SELECT
    txn_month,
    COUNT(*) AS txn_count,
    ROUND(SUM(amount_vnd) / 1e9, 2) AS total_gmv_bn_vnd
FROM fact_transactions
WHERE transaction_type = 'BILL_PAYMENT'
  AND txn_month >= '2026-06'
GROUP BY txn_month
ORDER BY txn_month;
""".strip(),
    },
}


def generate_sql_with_gemini(question: str, api_key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    prompt = (
        f"You are a Senior Data Analyst at a Vietnamese digital bank.\n"
        f"{SCHEMA_CONTEXT}\n\n"
        f"Convert the user's question into a single valid SQLite SELECT query. "
        f"Return ONLY the SQL query without markdown fences or explanation.\n"
        f"Question: {question}"
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        text = re.sub(r"^```sql\s*|\s*```$", "", text, flags=re.IGNORECASE | re.MULTILINE).strip()
        return text
    except (urllib.error.URLError, KeyError, IndexError) as exc:
        raise RuntimeError(f"Gemini API call failed: {exc}") from exc


def generate_sql_offline(question: str) -> str:
    q = question.lower()
    if any(k in q for k in ("kênh", "channel", "ltv", "thẻ tín dụng", "credit card")):
        return OFFLINE_DEMO_CASES["1"]["sql"]
    if any(k in q for k in ("voucher", "lỗ", "khuyến mãi", "segment", "phân khúc")):
        return OFFLINE_DEMO_CASES["2"]["sql"]
    if any(k in q for k in ("lỗi", "thất bại", "fail", "hóa đơn", "bill", "2026-08")):
        return """
SELECT
    txn_month,
    COUNT(*) AS total_txns,
    SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_txns,
    ROUND(100.0 * SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failure_rate_pct
FROM fact_transactions
WHERE transaction_type = 'BILL_PAYMENT'
  AND txn_month >= '2026-05'
GROUP BY txn_month
ORDER BY txn_month;
""".strip()
    if any(k in q for k in ("aha", "14 ngày", "retention", "giữ chân")):
        return """
SELECT
    hit_aha_moment,
    COUNT(*) AS user_count,
    ROUND(100.0 * SUM(CASE WHEN recency_days <= 60 THEN 1 ELSE 0 END) / COUNT(*), 2) AS active_60d_pct,
    ROUND(AVG(net_ltv_proxy_vnd), 0) AS avg_net_ltv_vnd
FROM mart_customer_360
WHERE kyc_status = 'Verified'
GROUP BY hit_aha_moment;
""".strip()
    return OFFLINE_DEMO_CASES["1"]["sql"]


def verify_sql_guardrails(sql: str) -> list[tuple[str, str]]:
    """Pre-execution static verification checks on AI-generated SQL."""
    checks = []
    upper_sql = sql.upper().strip()

    # 1. Read-only check
    forbidden = ("INSERT ", "UPDATE ", "DELETE ", "DROP ", "ALTER ", "TRUNCATE ", "ATTACH ", "PRAGMA ")
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        checks.append(("FAIL", "Query must start with SELECT or WITH (read-only enforcement)."))
    elif any(kw in upper_sql for kw in forbidden):
        checks.append(("FAIL", "Forbidden write/DDL keyword detected in AI SQL."))
    else:
        checks.append(("PASS", "Read-only SQL guardrail satisfied."))

    # 2. Governed layer check (prevent querying uncleaned raw_ tables)
    if re.search(r"\bRAW_[A-Z_]+\b", upper_sql):
        checks.append(("FAIL", "AI attempted to query uncleaned raw_* table instead of governed Star Schema."))
    else:
        checks.append(("PASS", "Semantic governance: queries only cleaned Star Schema / Mart tables."))

    # 3. Business logic check: if querying fact_transactions GMV/amount without filtering status
    uses_fact_txn = "FACT_TRANSACTIONS" in upper_sql
    sums_amount = "AMOUNT_VND" in upper_sql or "GROSS_TXN_REVENUE_VND" in upper_sql
    checks_status = "STATUS" in upper_sql
    if uses_fact_txn and sums_amount and not checks_status:
        checks.append((
            "WARN",
            "Business Logic Alert: Query sums transaction amount on fact_transactions WITHOUT filtering `status = 'SUCCESS'`. "
            "Failed/reversed transactions will inflate GMV!"
        ))
    else:
        checks.append(("PASS", "Business logic check: transaction status handling verified."))

    return checks


def verify_result_sanity(cols: list[str], rows: list[tuple]) -> list[tuple[str, str]]:
    """Post-execution statistical & data-quality sanity checks."""
    checks = []
    if not rows:
        checks.append(("WARN", "Query returned 0 rows — verify filter conditions or date range."))
        return checks

    checks.append(("PASS", f"Returned {len(rows)} row(s) cleanly."))

    # Sample size check if a count column exists
    for idx, c in enumerate(cols):
        if c.lower() in ("users", "user_count", "txn_count", "total_txns", "reached_users"):
            small_groups = [r[idx] for r in rows if isinstance(r[idx], (int, float)) and r[idx] < 30]
            if small_groups:
                checks.append(("WARN", f"Small sample size detected in '{c}' (min={min(small_groups)} < 30). Avoid over-interpreting percentages."))
            else:
                checks.append(("PASS", f"Sample size check on '{c}': all groups >= 30 observations."))
            break

    # Null check
    null_cells = sum(1 for r in rows for v in r if v is None)
    if null_cells > 0:
        checks.append(("WARN", f"Result contains {null_cells} NULL cell(s). Consider COALESCE or explicit NULL handling."))

    return checks


def run_verified_query(conn: sqlite3.Connection, question: str, sql: str):
    print("\n" + "=" * 78)
    print(f"QUESTION: {question}")
    print("-" * 78)
    print("[1] AI-GENERATED SQL:")
    print(sql)

    pre_checks = verify_sql_guardrails(sql)
    print("\n[2] PRE-EXECUTION GUARDRAILS:")
    blocked = False
    for lvl, msg in pre_checks:
        print(f"  [{lvl}] {msg}")
        if lvl == "FAIL":
            blocked = True

    if blocked:
        print("\n[BLOCKED] Execution halted by verification layer.")
        return

    cur = conn.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()

    post_checks = verify_result_sanity(cols, rows)
    print("\n[3] POST-EXECUTION SANITY CHECKS:")
    for lvl, msg in post_checks:
        print(f"  [{lvl}] {msg}")

    print("\n[4] VERIFIED QUERY RESULT:")
    widths = [max(len(str(c)), max((len(str(r[i])) for r in rows[:15]), default=0)) for i, c in enumerate(cols)]
    print("  " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cols)))
    print("  " + "-" * (sum(widths) + 3 * (len(cols) - 1)))
    for r in rows[:15]:
        print("  " + " | ".join(str(r[i]).ljust(widths[i]) for i in range(len(cols))))


def main():
    parser = argparse.ArgumentParser(description="TPBank Verified AI Analyst Prototype")
    parser.add_argument("--demo", action="store_true", help="Run built-in demo cases including AI mistake catch")
    parser.add_argument("--ask", type=str, help="Ask a single question in Vietnamese or English")
    args = parser.parse_args()

    if not os.path.exists(DB_PATH):
        print(f"Error: Warehouse DB not found at {DB_PATH}. Run scripts/build_warehouse.py first.")
        return

    conn = sqlite3.connect(DB_PATH)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    mode_label = "Gemini Live API" if api_key else "Offline Demo Engine (set GEMINI_API_KEY for live LLM)"
    print(f"Verified AI Analyst initialized [{mode_label}]")

    if args.demo:
        for key in ("1", "2", "3"):
            case = OFFLINE_DEMO_CASES[key]
            run_verified_query(conn, case["question"], case["sql"])
    elif args.ask:
        sql = generate_sql_with_gemini(args.ask, api_key) if api_key else generate_sql_offline(args.ask)
        run_verified_query(conn, args.ask, sql)
    else:
        print("Nhập câu hỏi tiếng Việt (gõ 'exit' để thoát):")
        while True:
            q = input("\nBạn hỏi AI > ").strip()
            if not q or q.lower() in ("exit", "quit", "q"):
                break
            sql = generate_sql_with_gemini(q, api_key) if api_key else generate_sql_offline(q)
            run_verified_query(conn, q, sql)

    conn.close()


if __name__ == "__main__":
    main()
