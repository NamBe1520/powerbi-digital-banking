
from pathlib import Path
import pandas as pd

from etl.common.file_reader import read_file
from etl.common.schema_validator import (
    validate_columns,
    validate_dataframe
)
from etl.common.bulk_loader import bulk_insert
from etl.common.logger import get_logger


logger = get_logger("TRANSACTIONS_INGESTION")

BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE_FILE = (
    BASE_DIR
    / "data"
    / "raw"
    / "raw_transactions.csv"
)

TARGET_TABLE = "raw_transactions"
TARGET_SCHEMA = "dbo"

REQUIRED_COLUMNS = [
    "transaction_id",
    "customer_id",
    "transaction_timestamp",
    "transaction_type",
    "merchant_category",
    "amount_vnd",
    "fee_vnd",
    "cashback_vnd",
    "channel",
    "status"
]


def extract():
    """Extract transactions from CSV."""

    logger.info("Starting transactions extraction")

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
        dataset_name="transactions"
    )

    validate_columns(
        dataframe,
        REQUIRED_COLUMNS,
        dataset_name="transactions"
    )

    logger.info("Transactions schema validation passed")


def transform(dataframe):
    """Transform transactions into SQL Server compatible types."""

    dataframe = dataframe.copy()

    # Normalize column names
    dataframe.columns = [
        column.strip().upper()
        for column in dataframe.columns
    ]

    # Convert TRANSACTION_TIMESTAMP to DATETIME2
    dataframe["TRANSACTION_TIMESTAMP"] = pd.to_datetime(
        dataframe["TRANSACTION_TIMESTAMP"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    )

    # Convert monetary columns to INT
    numeric_columns = [
        "AMOUNT_VND",
        "FEE_VND",
        "CASHBACK_VND"
    ]

    for column in numeric_columns:
        numeric_values = pd.to_numeric(
            dataframe[column],
            errors="raise"
        )

        # Ensure values are whole numbers
        if (numeric_values.dropna() % 1 != 0).any():
            raise ValueError(
                f"{column} contains non-integer values"
            )

        # Ensure values fit SQL Server INT range
        if (
            (numeric_values.dropna() < -2147483648).any()
            or (numeric_values.dropna() > 2147483647).any()
        ):
            raise ValueError(
                f"{column} contains values outside SQL INT range"
            )

        dataframe[column] = numeric_values.astype("Int64")

    # Preserve NULL in MERCHANT_CATEGORY
    # and convert all pandas missing values to Python None
    dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    logger.info(
        "Transactions transformation completed: %s rows",
        len(dataframe)
    )

    logger.info(
        "NULL merchant categories: %s",
        dataframe["MERCHANT_CATEGORY"].isna().sum()
    )

    return dataframe


def load(dataframe):
    """Load transactions into SQL Server."""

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
    """Execute transactions ingestion pipeline."""

    logger.info("=" * 60)
    logger.info("TRANSACTIONS INGESTION STARTED")

    try:
        dataframe = extract()

        validate(dataframe)

        dataframe = transform(dataframe)

        inserted_rows = load(dataframe)

        logger.info(
            "TRANSACTIONS INGESTION SUCCESS | Rows: %s",
            inserted_rows
        )

        return inserted_rows

    except Exception:
        logger.exception("TRANSACTIONS INGESTION FAILED")
        raise

    finally:
        logger.info("TRANSACTIONS INGESTION FINISHED")


if __name__ == "__main__":
    run()
