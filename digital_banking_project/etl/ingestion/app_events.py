
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("APP_EVENTS_INGESTION")

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    BASE_DIR / "data" / "raw" / "raw_app_events.csv"
)

TARGET_TABLE = "raw_app_events"
TARGET_SCHEMA = "dbo"

REQUIRED_COLUMNS = [
    "event_id",
    "customer_id",
    "event_timestamp",
    "event_name",
    "device_os",
    "app_version",
    "session_duration_sec"
]


def extract():
    """Extract app events from CSV."""

    logger.info("Starting app events extraction")

    dataframe = read_file(SOURCE_FILE)

    logger.info(
        "Extracted %s rows from %s",
        len(dataframe),
        SOURCE_FILE.name
    )

    return dataframe


def validate(dataframe):
    """Validate source data."""

    validate_dataframe(
        dataframe,
        dataset_name="app_events"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="app_events"
    )

    logger.info("App events validation passed")


def transform(dataframe):
    """Transform source data into SQL-compatible format."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert EVENT_TIMESTAMP to datetime
    dataframe["EVENT_TIMESTAMP"] = pd.to_datetime(
        dataframe["EVENT_TIMESTAMP"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    )

    # Convert SESSION_DURATION_SEC to integer
    dataframe["SESSION_DURATION_SEC"] = (
        pd.to_numeric(
            dataframe["SESSION_DURATION_SEC"],
            errors="raise"
        ).astype("Int64")
    )

    # Convert missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "App events transformation completed: %s rows",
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
    """Execute app events ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("APP EVENTS INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "APP EVENTS INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception("APP EVENTS INGESTION FAILED")
        raise

    finally:
        logger.info("APP EVENTS INGESTION FINISHED")


if __name__ == "__main__":
    run()
