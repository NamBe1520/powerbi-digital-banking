
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("CAMPAIGN_TOUCHES_INGESTION")

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    BASE_DIR / "data" / "raw" / "raw_campaign_touches.csv"
)

TARGET_TABLE = "raw_campaign_touches"
TARGET_SCHEMA = "dbo"

REQUIRED_COLUMNS = [
    "touch_id",
    "customer_id",
    "campaign_id",
    "touch_date",
    "status",
    "reward_amount_vnd"
]


def extract():
    """Extract campaign touches from CSV."""

    logger.info("Starting campaign touches extraction")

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
        dataset_name="campaign_touches"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="campaign_touches"
    )

    logger.info("Campaign touches schema validation passed")


def transform(dataframe):
    """Transform campaign touches into SQL-compatible format."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert TOUCH_DATE to DATE
    dataframe["TOUCH_DATE"] = pd.to_datetime(
        dataframe["TOUCH_DATE"],
        format="%Y-%m-%d",
        errors="raise"
    ).dt.date

    # Convert REWARD_AMOUNT_VND to INT
    dataframe["REWARD_AMOUNT_VND"] = (
        pd.to_numeric(
            dataframe["REWARD_AMOUNT_VND"],
            errors="raise"
        ).astype("Int64")
    )

    # Convert pandas missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "Campaign touches transformation completed: %s rows",
        len(dataframe)
    )

    return dataframe


def load(dataframe):
    """Load campaign touches into SQL Server."""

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
    """Execute campaign touches ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("CAMPAIGN TOUCHES INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "CAMPAIGN TOUCHES INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception("CAMPAIGN TOUCHES INGESTION FAILED")
        raise

    finally:
        logger.info("CAMPAIGN TOUCHES INGESTION FINISHED")


if __name__ == "__main__":
    run()
