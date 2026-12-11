
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from etl.common.database_connection import get_connection

from etl.ingestion import (
    customers,
    app_events,
    campaigns,
    campaign_touches,
    customer_support_tickets,
    products_holdings,
    transactions,
)


# =====================================================
# CONFIGURATION
# =====================================================

DATASETS = {
    "customers": {
        "module": customers,
        "table": "raw_customers",
        "expected_rows": 25038,
    },
    "app_events": {
        "module": app_events,
        "table": "raw_app_events",
        "expected_rows": 396429,
    },
    "campaigns": {
        "module": campaigns,
        "table": "raw_campaigns",
        "expected_rows": 12,
    },
    "campaign_touches": {
        "module": campaign_touches,
        "table": "raw_campaign_touches",
        "expected_rows": 27778,
    },
    "customer_support_tickets": {
        "module": customer_support_tickets,
        "table": "raw_customer_support_tickets",
        "expected_rows": 4348,
    },
    "products_holdings": {
        "module": products_holdings,
        "table": "raw_products_holdings",
        "expected_rows": 32582,
    },
    "transactions": {
        "module": transactions,
        "table": "raw_transactions",
        "expected_rows": 576484,
    },
}


# =====================================================
# DATABASE CHECK
# =====================================================

def get_table_count(table_name):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            f"SELECT COUNT_BIG(*) FROM dbo.[{table_name}]"
        )

        return cursor.fetchone()[0]

    finally:
        connection.close()


# =====================================================
# ETL TASK
# =====================================================

def run_ingestion(dataset_name, **context):

    config = DATASETS[dataset_name]

    table_name = config["table"]
    expected_rows = config["expected_rows"]
    ingestion_module = config["module"]

    current_rows = get_table_count(table_name)

    print(f"Dataset: {dataset_name}")
    print(f"Current rows: {current_rows}")
    print(f"Expected rows: {expected_rows}")

    # Case 1: Table already contains complete data
    if current_rows == expected_rows:

        print(
            f"SKIPPED: {table_name} already contains "
            f"{expected_rows} rows."
        )

        return expected_rows

    # Case 2: Table is not empty but count differs
    if current_rows > 0:

        raise ValueError(
            f"Table {table_name} contains {current_rows} rows, "
            f"but expected {expected_rows}. "
            "Manual investigation required."
        )

    # Case 3: Table is empty -> run ingestion
    inserted_rows = ingestion_module.run()

    if inserted_rows != expected_rows:

        raise ValueError(
            f"Ingestion row count mismatch for {table_name}. "
            f"Inserted: {inserted_rows}, "
            f"Expected: {expected_rows}"
        )

    print(
        f"SUCCESS: {table_name} loaded "
        f"{inserted_rows} rows."
    )

    return inserted_rows


# =====================================================
# DAG CONFIGURATION
# =====================================================

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}


with DAG(
    dag_id="tpbank_digital_banking_etl",
    description="ETL pipeline for TPBank Digital Banking data",
    default_args=default_args,
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["tpbank", "etl", "sql-server"],
) as dag:

    tasks = {}

    for dataset_name in DATASETS:

        tasks[dataset_name] = PythonOperator(
            task_id=f"ingest_{dataset_name}",
            python_callable=run_ingestion,
            op_kwargs={
                "dataset_name": dataset_name,
            },
        )

    # Run all 7 ingestion tasks in parallel
