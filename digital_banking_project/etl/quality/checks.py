
import pandas as pd

from etl.common.logger import get_logger


logger = get_logger("DATA_QUALITY")


def check_not_null(dataframe, columns, dataset_name="unknown"):
    """
    Check NULL values in required columns.
    """

    failed = {}

    for column in columns:
        null_count = dataframe[column].isna().sum()

        if null_count > 0:
            failed[column] = int(null_count)

    if failed:
        logger.error(
            "%s | NOT NULL CHECK FAILED: %s",
            dataset_name,
            failed
        )
        return False

    logger.info(
        "%s | NOT NULL CHECK PASSED",
        dataset_name
    )

    return True


def check_duplicates(dataframe, key_columns, dataset_name="unknown"):
    """
    Check duplicate records based on business key columns.
    """

    duplicate_count = dataframe.duplicated(
        subset=key_columns
    ).sum()

    if duplicate_count > 0:
        logger.error(
            "%s | DUPLICATE CHECK FAILED: %s duplicate rows",
            dataset_name,
            duplicate_count
        )
        return False

    logger.info(
        "%s | DUPLICATE CHECK PASSED",
        dataset_name
    )

    return True


def check_row_count(
    dataframe,
    expected_count=None,
    min_count=1,
    dataset_name="unknown"
):
    """
    Check whether row count meets the expected condition.
    """

    actual_count = len(dataframe)

    if expected_count is not None:
        passed = actual_count == expected_count
    else:
        passed = actual_count >= min_count

    if not passed:
        logger.error(
            "%s | ROW COUNT CHECK FAILED | Actual: %s | Expected: %s",
            dataset_name,
            actual_count,
            expected_count if expected_count is not None else min_count
        )
        return False

    logger.info(
        "%s | ROW COUNT CHECK PASSED | Rows: %s",
        dataset_name,
        actual_count
    )

    return True


def check_numeric_range(
    dataframe,
    column,
    min_value=None,
    max_value=None,
    dataset_name="unknown"
):
    """
    Check numeric values against allowed boundaries.
    """

    values = pd.to_numeric(
        dataframe[column],
        errors="coerce"
    )

    failed = False

    if min_value is not None:
        failed = failed or (values < min_value).any()

    if max_value is not None:
        failed = failed or (values > max_value).any()

    if failed:
        logger.error(
            "%s | NUMERIC RANGE CHECK FAILED | Column: %s",
            dataset_name,
            column
        )
        return False

    logger.info(
        "%s | NUMERIC RANGE CHECK PASSED | Column: %s",
        dataset_name,
        column
    )

    return True
