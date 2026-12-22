"""Connection and script execution helpers. Settings come from environment variables."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SCRIPTS = [
    "sql/source_schema/001_create_database.sql",
    "sql/source_schema/002_schemas.sql",
    "sql/source_schema/003_src_tables.sql",
    "sql/source_schema/004_src_triggers.sql",
    "sql/staging/010_stg_tables.sql",
    "sql/staging/011_etl_tables.sql",
    "sql/warehouse/020_dw_tables.sql",
    "sql/stored_procedures/030_validate_inbound.sql",
]


def batches(script):
    """Split on GO lines, which are a client convention and not T-SQL."""
    parts = re.split(r"^\s*GO\s*$", script, flags=re.MULTILINE | re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]


def connect(database=None, autocommit=True):
    import pyodbc  # imported here so tests without a server do not need the driver

    database = database or os.environ.get("MSSQL_DATABASE", "LegalOperations")
    password = os.environ["MSSQL_SA_PASSWORD"].replace("}", "}}")
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={os.environ.get('MSSQL_HOST', 'localhost')},"
        f"{os.environ.get('MSSQL_PORT', '1433')};"
        f"DATABASE={database};UID=sa;PWD={{{password}}};"
        # The throwaway CI container has a self-signed certificate.
        "Encrypt=yes;TrustServerCertificate=yes",
        autocommit=autocommit, timeout=30)
