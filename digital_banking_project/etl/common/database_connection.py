
import os
import pyodbc

from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """
    Create SQL Server connection using environment variables.
    """

    server = os.getenv("SQL_SERVER")
    database = os.getenv("SQL_DATABASE", "master")
    username = os.getenv("SQL_USERNAME")
    password = os.getenv("SQL_PASSWORD")
    driver = os.getenv(
        "SQL_DRIVER",
        "ODBC Driver 18 for SQL Server"
    )

    encrypt = os.getenv("SQL_ENCRYPT", "yes")
    trust_certificate = os.getenv(
        "SQL_TRUST_SERVER_CERTIFICATE",
        "yes"
    )

    required = {
        "SQL_SERVER": server,
        "SQL_USERNAME": username,
        "SQL_PASSWORD": password
    }

    missing = [
        key for key, value in required.items()
        if not value
    ]

    if missing:
        raise ValueError(
            f"Missing environment variables: {missing}"
        )

    connection_string = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={username};"
        f"PWD={password};"
        f"Encrypt={encrypt};"
        f"TrustServerCertificate={trust_certificate};"
    )

    return pyodbc.connect(
        connection_string,
        timeout=30
    )


def test_connection():
    """
    Test SQL Server connection.
    """

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                @@SERVERNAME,
                DB_NAME(),
                GETDATE()
        """)

        result = cursor.fetchone()

        print("SQL Server connection successful!")
        print("Server:", result[0])
        print("Database:", result[1])
        print("Server time:", result[2])

    finally:
        connection.close()


if __name__ == "__main__":
    test_connection()
