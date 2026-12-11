"""
Loads raw CSV files into SQLite Data Warehouse, builds the Star Schema & Customer 360 Mart,
and runs automated Data Quality (DQ) assertions.
"""

import csv
import os
import sqlite3
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
WH_DIR = os.path.join(BASE_DIR, "data", "warehouse")
SQL_FILE = os.path.join(BASE_DIR, "sql", "01_create_star_schema.sql")
DB_PATH = os.path.join(WH_DIR, "tpbank_dwh.db")

os.makedirs(WH_DIR, exist_ok=True)

CSV_TABLES = [
    "raw_customers",
    "raw_campaigns",
    "raw_campaign_touches",
    "raw_app_events",
    "raw_transactions",
    "raw_products_holdings",
    "raw_customer_support_tickets",
]


def load_csv_to_sqlite(conn, table_name, csv_path):
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        headers = next(reader)
        cols_def = ", ".join(f'"{h}" TEXT' for h in headers)
        conn.execute(f"DROP TABLE IF EXISTS {table_name};")
        conn.execute(f"CREATE TABLE {table_name} ({cols_def});")

        placeholders = ", ".join("?" for _ in headers)
        insert_sql = f"INSERT INTO {table_name} VALUES ({placeholders});"

        batch = []
        total = 0
        for row in reader:
            batch.append(row)
            if len(batch) >= 20_000:
                conn.executemany(insert_sql, batch)
                total += len(batch)
                batch.clear()
        if batch:
            conn.executemany(insert_sql, batch)
            total += len(batch)
        return total


def run_dq_checks(conn):
    print("\n=== DATA QUALITY & CLEANING AUDIT REPORT ===")
    checks = [
        (
            "Duplicate customer_id in raw_customers (removed in dim_customers)",
            "SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM raw_customers;",
            "SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM dim_customers;",
        ),
        (
            "City naming / whitespace anomalies fixed (e.g., 'TP HCM', ' Hà Nội ')",
            "SELECT COUNT(*) FROM raw_customers WHERE city != TRIM(city) OR city IN ('TP HCM', 'TP. HCM');",
            "SELECT COUNT(*) FROM dim_customers WHERE city != TRIM(city) OR city IN ('TP HCM', 'TP. HCM');",
        ),
        (
            "Birth year outliers (<1940 or >2008) nullified",
            "SELECT COUNT(*) FROM raw_customers WHERE CAST(birth_year AS INTEGER) < 1940 OR CAST(birth_year AS INTEGER) > 2008;",
            "SELECT COUNT(*) FROM dim_customers WHERE birth_year < 1940 OR birth_year > 2008;",
        ),
        (
            "Negative transaction amounts filtered out of fact_transactions",
            "SELECT COUNT(*) FROM raw_transactions WHERE CAST(amount_vnd AS INTEGER) <= 0;",
            "SELECT COUNT(*) FROM fact_transactions WHERE amount_vnd <= 0;",
        ),
        (
            "Orphan transactions (no matching customer in dim_customers)",
            "SELECT COUNT(*) FROM fact_transactions f LEFT JOIN dim_customers d ON f.customer_id = d.customer_id WHERE d.customer_id IS NULL;",
            "SELECT COUNT(*) FROM fact_transactions f LEFT JOIN dim_customers d ON f.customer_id = d.customer_id WHERE d.customer_id IS NULL;",
        ),
    ]

    all_passed = True
    for label, raw_sql, clean_sql in checks:
        raw_cnt = conn.execute(raw_sql).fetchone()[0]
        clean_cnt = conn.execute(clean_sql).fetchone()[0]
        status = "PASS" if clean_cnt == 0 else "FAIL"
        if clean_cnt != 0:
            all_passed = False
        print(f"[{status}] {label}: Raw issues = {raw_cnt:,} -> After Cleaning = {clean_cnt:,}")

    return all_passed


def main():
    t0 = time.time()
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")

    print(f"Loading raw CSV files into {DB_PATH}...")
    for tbl in CSV_TABLES:
        csv_path = os.path.join(RAW_DIR, f"{tbl}.csv")
        cnt = load_csv_to_sqlite(conn, tbl, csv_path)
        print(f"  Loaded {tbl}: {cnt:,} rows")
    conn.commit()

    print("\nExecuting Star Schema & Customer 360 Mart SQL...")
    with open(SQL_FILE, "r", encoding="utf-8") as f:
        sql_script = f.read()
    conn.executescript(sql_script)
    conn.commit()

    passed = run_dq_checks(conn)

    print("\n=== STAR SCHEMA ROW COUNTS ===")
    for tbl in [
        "dim_customers", "dim_campaigns", "dim_date",
        "fact_transactions", "fact_app_events", "fact_product_holdings",
        "fact_campaign_touches", "fact_support_tickets", "mart_customer_360"
    ]:
        cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl};").fetchone()[0]
        print(f"  {tbl:<25}: {cnt:>10,} rows")

    conn.close()
    elapsed = time.time() - t0
    print(f"\nWarehouse built in {elapsed:.1f}s. DQ Status: {'ALL PASSED' if passed else 'ISSUES FOUND'}")


if __name__ == "__main__":
    main()
