
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("PRODUCTS_HOLDINGS_INGESTION")

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    BASE_DIR
    / "data"
    / "raw"
    / "raw_products_holdings.csv"
)

TARGET_TABLE = "raw_products_holdings"
TARGET_SCHEMA = "dbo"

REQUIRED_COLUMNS = [
    "holding_id",
    "customer_id",
    "product_type",
    "open_date",
    "close_date",
    "status",
    "current_balance_vnd",
    "credit_limit_vnd",
    "interest_spread_annual_pct"
]


def extract():
    """Extract products holdings from CSV."""

    logger.info("Starting products holdings extraction")

    dataframe = read_file(SOURCE_FILE)

    logger.info(
        "Extracted %s rows from %s",
        len(dataframe),
        SOURCE_FILE.name
    )

    return dataframe


def validate(dataframe):
    """Validate source DataFrame."""

    validate_dataframe(
        dataframe,
        dataset_name="products_holdings"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="products_holdings"
    )

    logger.info("Products holdings schema validation passed")


def transform(dataframe):
    """Transform source data into SQL Server compatible types."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert OPEN_DATE to DATE
    dataframe["OPEN_DATE"] = pd.to_datetime(
        dataframe["OPEN_DATE"],
        format="%Y-%m-%d",
        errors="raise"
    ).dt.date

    # Preserve NULL values in CLOSE_DATE.
    # The target SQL column is NVARCHAR(MAX).
    dataframe["CLOSE_DATE"] = (
        dataframe["CLOSE_DATE"].astype("string")
    )

    # Convert numeric columns
    dataframe["CURRENT_BALANCE_VND"] = pd.to_numeric(
        dataframe["CURRENT_BALANCE_VND"],
        errors="raise"
    ).astype("Int64")

    dataframe["CREDIT_LIMIT_VND"] = pd.to_numeric(
        dataframe["CREDIT_LIMIT_VND"],
        errors="raise"
    ).astype("Int64")

    dataframe["INTEREST_SPREAD_ANNUAL_PCT"] = pd.to_numeric(
        dataframe["INTEREST_SPREAD_ANNUAL_PCT"],
        errors="raise"
    ).astype(float)

    # Convert pandas missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "Products holdings transformation completed: %s rows",
        len(dataframe)
    )

    return dataframe


def load(dataframe):
    """Load products holdings into SQL Server."""

    inserted_rows = bulk_insert(
        dataframe=dataframe,
        table_name=TARGET_TABLE,
        schema_name=TARGET_SCHEMA,
        batch_size=5000
    )

    logger.info(
        "Loaded %s rows into %s.%s",
        inserted_rows,
        TARGET_SCHEMA,
        TARGET_TABLE
    )

    return inserted_rows


def run():
    """Execute products holdings ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("PRODUCTS HOLDINGS INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "PRODUCTS HOLDINGS INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception("PRODUCTS HOLDINGS INGESTION FAILED")
        raise

    finally:
        logger.info("PRODUCTS HOLDINGS INGESTION FINISHED")


if __name__ == "__main__":
    run()
