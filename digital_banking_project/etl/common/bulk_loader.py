
import re
import pandas as pd

from etl.common.database_connection import get_connection


def validate_identifier(value):
    """
    Only allow simple SQL identifiers.
    Prevent unsafe SQL identifiers.
    """
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Invalid SQL identifier: {value}")

    return f"[{value}]"


def bulk_insert(
    dataframe,
    table_name,
    schema_name="dbo",
    batch_size=5000
):
    """
    Insert DataFrame into an existing SQL Server table.

    Safety:
    - Refuse insertion if target table is not empty.
    - Use table lock to prevent concurrent duplicate loads.
    - Commit all batches in one transaction.
    - Rollback if any batch fails.
    """

    if dataframe is None or dataframe.empty:
        raise ValueError("DataFrame is empty")

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")

    if dataframe.columns.duplicated().any():
        raise ValueError("DataFrame contains duplicated columns")

    schema = validate_identifier(schema_name)
    table = validate_identifier(table_name)

    columns = [
        validate_identifier(str(column))
        for column in dataframe.columns
    ]

    column_sql = ", ".join(columns)
    placeholders = ", ".join(["?"] * len(columns))

    insert_sql = f"""
        INSERT INTO {schema}.{table}
        ({column_sql})
        VALUES ({placeholders})
    """

    check_sql = f"""
        SELECT COUNT_BIG(*)
        FROM {schema}.{table} WITH (TABLOCKX, HOLDLOCK)
    """

    clean_df = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Lock target table and check existing data
        cursor.execute(check_sql)
        existing_rows = cursor.fetchone()[0]

        if existing_rows > 0:
            raise RuntimeError(
                f"Target table {schema_name}.{table_name} "
                f"already contains {existing_rows} rows. "
                "Insertion cancelled to prevent duplicate loading."
            )

        cursor.fast_executemany = True

        total_rows = len(clean_df)

        for start in range(0, total_rows, batch_size):
            batch = clean_df.iloc[
                start:start + batch_size
            ]

            records = list(
                batch.itertuples(
                    index=False,
                    name=None
                )
            )

            cursor.executemany(insert_sql, records)

        connection.commit()

        return total_rows

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
