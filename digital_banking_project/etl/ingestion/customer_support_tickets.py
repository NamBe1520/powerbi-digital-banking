
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("CUSTOMER_SUPPORT_TICKETS_INGESTION")

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    BASE_DIR / "data" / "raw"
    / "raw_customer_support_tickets.csv"
)

TARGET_TABLE = "raw_customer_support_tickets"
TARGET_SCHEMA = "dbo"

REQUIRED_COLUMNS = [
    "ticket_id",
    "customer_id",
    "created_at",
    "category",
    "channel",
    "resolution_hours",
    "csat_score"
]


def extract():
    """Extract customer support tickets from CSV."""

    logger.info("Starting customer support tickets extraction")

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
        dataset_name="customer_support_tickets"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="customer_support_tickets"
    )

    logger.info("Customer support tickets schema validation passed")


def transform(dataframe):
    """Transform source data into SQL-compatible format."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert CREATED_AT to DATETIME2-compatible datetime
    dataframe["CREATED_AT"] = pd.to_datetime(
        dataframe["CREATED_AT"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    )

    # Convert RESOLUTION_HOURS to FLOAT
    dataframe["RESOLUTION_HOURS"] = pd.to_numeric(
        dataframe["RESOLUTION_HOURS"],
        errors="raise"
    ).astype(float)

    # Convert CSAT_SCORE to INT
    dataframe["CSAT_SCORE"] = pd.to_numeric(
        dataframe["CSAT_SCORE"],
        errors="raise"
    ).astype("Int64")

    # Convert pandas missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "Customer support tickets transformation completed: %s rows",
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
    """Execute customer support tickets ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("CUSTOMER SUPPORT TICKETS INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "CUSTOMER SUPPORT TICKETS INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception(
            "CUSTOMER SUPPORT TICKETS INGESTION FAILED"
        )
        raise

    finally:
        logger.info(
            "CUSTOMER SUPPORT TICKETS INGESTION FINISHED"
        )


if __name__ == "__main__":
    run()
