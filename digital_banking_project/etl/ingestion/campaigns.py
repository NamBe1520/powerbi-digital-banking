
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("CAMPAIGNS_INGESTION")

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    BASE_DIR / "data" / "raw" / "raw_campaigns.csv"
)

TARGET_TABLE = "raw_campaigns"
TARGET_SCHEMA = "dbo"

REQUIRED_COLUMNS = [
    "campaign_id",
    "campaign_name",
    "campaign_type",
    "target_segment",
    "channel",
    "start_date",
    "end_date",
    "budget_vnd",
    "reward_per_user_vnd"
]


def extract():
    """Extract campaign data from CSV."""

    logger.info("Starting campaigns extraction")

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
        dataset_name="campaigns"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="campaigns"
    )

    logger.info("Campaigns schema validation passed")


def transform(dataframe):
    """Transform campaign data into SQL-compatible format."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert date columns
    for column in ["START_DATE", "END_DATE"]:
        dataframe[column] = pd.to_datetime(
            dataframe[column],
            format="%Y-%m-%d",
            errors="raise"
        ).dt.date

    # Convert BUDGET_VND to BIGINT
    dataframe["BUDGET_VND"] = (
        pd.to_numeric(
            dataframe["BUDGET_VND"],
            errors="raise"
        ).astype("Int64")
    )

    # Convert REWARD_PER_USER_VND to INT
    dataframe["REWARD_PER_USER_VND"] = (
        pd.to_numeric(
            dataframe["REWARD_PER_USER_VND"],
            errors="raise"
        ).astype("Int64")
    )

    # Convert pandas missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "Campaigns transformation completed: %s rows",
        len(dataframe)
    )

    return dataframe


def load(dataframe):
    """Load campaign data into SQL Server."""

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
    """Execute campaigns ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("CAMPAIGNS INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "CAMPAIGNS INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception("CAMPAIGNS INGESTION FAILED")
        raise

    finally:
        logger.info("CAMPAIGNS INGESTION FINISHED")


if __name__ == "__main__":
    run()
