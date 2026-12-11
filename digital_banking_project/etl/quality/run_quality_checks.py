
from etl.common.file_reader import read_file
from etl.common.logger import get_logger

from etl.quality.checks import (
    check_not_null,
    check_duplicates,
    check_row_count
)


logger = get_logger("QUALITY_RUNNER")


BASE_PATH = "data/raw"


DATASETS = {
    "customers": {
        "file": "raw_customers.csv",
        "expected_rows": 25038,
        "primary_key": ["customer_id"],
        "required_columns": [
            "customer_id"
        ]
    },

    "app_events": {
        "file": "raw_app_events.csv",
        "expected_rows": 396429,
        "primary_key": ["event_id"],
        "required_columns": [
            "event_id",
            "customer_id"
        ]
    },

    "campaigns": {
        "file": "raw_campaigns.csv",
        "expected_rows": 12,
        "primary_key": ["campaign_id"],
        "required_columns": [
            "campaign_id"
        ]
    },

    "campaign_touches": {
        "file": "raw_campaign_touches.csv",
        "expected_rows": 27778,
        "primary_key": ["touch_id"],
        "required_columns": [
            "touch_id",
            "customer_id",
            "campaign_id"
        ]
    },

    "customer_support_tickets": {
        "file": "raw_customer_support_tickets.csv",
        "expected_rows": 4348,
        "primary_key": ["ticket_id"],
        "required_columns": [
            "ticket_id",
            "customer_id"
        ]
    },

    "products_holdings": {
        "file": "raw_products_holdings.csv",
        "expected_rows": 32582,
        "primary_key": ["holding_id"],
        "required_columns": [
            "holding_id",
            "customer_id"
        ]
    },

    "transactions": {
        "file": "raw_transactions.csv",
        "expected_rows": 576484,
        "primary_key": ["transaction_id"],
        "required_columns": [
            "transaction_id",
            "customer_id"
        ]
    }
}


def run_dataset_quality(dataset_name, config):
    """Run quality checks for one dataset."""

    logger.info("=" * 60)
    logger.info("QUALITY CHECK STARTED: %s", dataset_name)

    file_path = f"{BASE_PATH}/{config['file']}"

    dataframe = read_file(file_path)

    results = []

    # Check row count
    results.append(
        check_row_count(
            dataframe,
            expected_count=config["expected_rows"],
            dataset_name=dataset_name
        )
    )

    # Check required columns for NULL
    results.append(
        check_not_null(
            dataframe,
            columns=config["required_columns"],
            dataset_name=dataset_name
        )
    )

    # Check duplicate primary keys
    results.append(
        check_duplicates(
            dataframe,
            key_columns=config["primary_key"],
            dataset_name=dataset_name
        )
    )

    passed = all(results)

    if passed:
        logger.info(
            "QUALITY CHECK PASSED: %s",
            dataset_name
        )
    else:
        logger.error(
            "QUALITY CHECK FAILED: %s",
            dataset_name
        )

    return passed


def run_all_quality_checks():
    """Run quality checks for all datasets."""

    logger.info("=" * 60)
    logger.info("DATA QUALITY VALIDATION STARTED")

    results = {}

    for dataset_name, config in DATASETS.items():
        try:
            results[dataset_name] = run_dataset_quality(
                dataset_name,
                config
            )

        except Exception:
            logger.exception(
                "Quality check error: %s",
                dataset_name
            )
            results[dataset_name] = False

    logger.info("=" * 60)
    logger.info("DATA QUALITY SUMMARY")

    for dataset_name, passed in results.items():
        status = "PASS" if passed else "FAIL"

        logger.info(
            "%s: %s",
            dataset_name,
            status
        )

    passed_count = sum(results.values())
    total_count = len(results)

    logger.info(
        "TOTAL: %s/%s DATASETS PASSED",
        passed_count,
        total_count
    )

    if passed_count != total_count:
        raise ValueError(
            "Data Quality validation failed. "
            "Please review the logs."
        )

    logger.info("ALL DATA QUALITY CHECKS PASSED")


if __name__ == "__main__":
    run_all_quality_checks()
