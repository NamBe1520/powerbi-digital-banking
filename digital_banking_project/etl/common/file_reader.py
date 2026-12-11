
from pathlib import Path
import pandas as pd


def read_file(file_path):
    """
    Read CSV, XLSX or XLS file into DataFrame.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {path}"
        )

    extension = path.suffix.lower()

    if extension == ".csv":

        encodings = [
            "utf-8-sig",
            "utf-8",
            "cp1258",
            "cp1252"
        ]

        last_error = None

        for encoding in encodings:
            try:
                return pd.read_csv(
                    path,
                    encoding=encoding,
                    sep=None,
                    engine="python",
                    dtype="string"
                )

            except UnicodeDecodeError as error:
                last_error = error

        raise last_error

    elif extension in [".xlsx", ".xls"]:

        return pd.read_excel(
            path,
            dtype="string"
        )

    else:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )
