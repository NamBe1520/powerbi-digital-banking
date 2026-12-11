
def validate_columns(
    dataframe,
    required_columns,
    dataset_name="unknown"
):
    """
    Check whether required columns exist.
    """

    actual_columns = set(dataframe.columns)

    required_columns = set(required_columns)

    missing_columns = (
        required_columns - actual_columns
    )

    if missing_columns:
        raise ValueError(
            f"Dataset {dataset_name} is missing "
            f"columns: {sorted(missing_columns)}"
        )

    print(
        f"Schema validation passed: {dataset_name}"
    )

    return True


def validate_dataframe(dataframe, dataset_name="unknown"):
    """
    Basic DataFrame validation.
    """

    if dataframe is None:
        raise ValueError("DataFrame is None")

    if dataframe.empty:
        raise ValueError(
            f"Dataset {dataset_name} is empty"
        )

    if dataframe.columns.duplicated().any():
        raise ValueError(
            f"Dataset {dataset_name} has duplicated columns"
        )

    if dataframe.columns.isnull().any():
        raise ValueError(
            f"Dataset {dataset_name} has null column names"
        )

    return True
