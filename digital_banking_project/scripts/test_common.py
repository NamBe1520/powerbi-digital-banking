
from pathlib import Path

from etl.common.file_reader import read_file
from etl.common.schema_validator import validate_dataframe
from etl.common.logger import get_logger


logger = get_logger("COMMON_TEST")

RAW_DIR = Path("data/raw")


def main():
    files = [
        file for file in RAW_DIR.iterdir()
        if file.suffix.lower() in [".csv", ".xlsx", ".xls"]
    ]

    if not files:
        logger.warning("No source files found!")
        return

    for file in sorted(files):

        logger.info(f"Processing: {file.name}")

        try:
            df = read_file(file)

            validate_dataframe(
                df,
                dataset_name=file.stem
            )

            logger.info(f"Rows: {len(df)}")
            logger.info(f"Columns: {len(df.columns)}")
            logger.info(f"Column names: {list(df.columns)}")

            logger.info("TEST PASSED")

        except Exception:
            logger.exception(
                f"TEST FAILED: {file.name}"
            )


if __name__ == "__main__":
    main()
