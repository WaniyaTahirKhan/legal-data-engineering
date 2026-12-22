import os
from pathlib import Path

import pytest

from python.utilities.sqlserver import ROOT, connect

REQUIRED = os.environ.get("REQUIRE_SQLSERVER") == "1"


def open_connection(autocommit):
    try:
        return connect(autocommit=autocommit)
    except Exception as error:
        if REQUIRED:  # in CI a missing server must fail, never skip
            raise
        pytest.skip(f"SQL Server not available: {type(error).__name__}")


@pytest.fixture(scope="session")
def data_dir():
    return ROOT / Path(os.environ.get("DATA_DIR", "data/raw"))


@pytest.fixture
def cursor():
    """A cursor whose changes are always rolled back."""
    connection = open_connection(autocommit=False)
    yield connection.cursor()
    connection.rollback()
    connection.close()


@pytest.fixture
def auto_cursor():
    connection = open_connection(autocommit=True)
    yield connection.cursor()
    connection.close()
