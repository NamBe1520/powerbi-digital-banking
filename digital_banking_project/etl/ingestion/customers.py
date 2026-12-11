
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("CUSTOMERS_INGESTION")

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Source configuration
SOURCE_FILE = (
    BASE_DIR / "data" / "raw" / "raw_customers.csv"
)

TARGET_TABLE = "raw_customers"
TARGET_SCHEMA = "dbo"

# Expected source columns
REQUIRED_COLUMNS = [
    "customer_id",
    "full_name",
    "gender",
    "birth_year",
    "age_group",
    "city",
    "occupation_segment",
    "monthly_income_tier",
    "acquisition_channel",
    "onboarding_date",
    "kyc_status",
    "referral_code_used"
]


def extract():
    """Read customer source data."""

    logger.info("Starting customer extraction")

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
        dataset_name="customers"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="customers"
    )

    logger.info("Customer schema validation passed")


def transform(dataframe):
    """Transform source data into SQL-compatible format."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert BIRTH_YEAR to nullable integer
    dataframe["BIRTH_YEAR"] = (
        pd.to_numeric(
            dataframe["BIRTH_YEAR"],
            errors="raise"
        ).astype("Int64")
    )

    # Convert ONBOARDING_DATE to SQL-compatible date
    dataframe["ONBOARDING_DATE"] = (
        pd.to_datetime(
            dataframe["ONBOARDING_DATE"],
            format="%Y-%m-%d",
            errors="raise"
        ).dt.date
    )

    # Convert pandas missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "Customer transformation completed: %s rows",
        len(dataframe)
    )

    return dataframe


def load(dataframe):
    """Load data into SQL Server."""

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
    """Execute customer ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("CUSTOMER INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "CUSTOMER INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception("CUSTOMER INGESTION FAILED")
        raise

    finally:
        logger.info("CUSTOMER INGESTION FINISHED")


if __name__ == "__main__":
    run()
