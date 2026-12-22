import sys

import pytest

from python.warehouse.build import ROOT, build

duckdb = pytest.importorskip("duckdb")
sys.path.insert(0, str(ROOT / "dashboard"))
from queries import QUERIES  # noqa: E402


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
    database = tmp_path_factory.mktemp("warehouse") / "test.duckdb"
    summary = build(scale=0.02, database=database)
    with duckdb.connect(str(database), read_only=True) as connection:
        yield connection, summary


@pytest.mark.parametrize("table, entity", [
    ("DimPracticeArea", "PracticeArea"), ("DimClient", "Client"),
    ("DimAttorney", "Attorney"), ("DimMatter", "Matter"),
    ("FactTimeEntries", "TimeEntry"), ("FactBilling", "Invoice"),
    ("FactMatterActivity", "MatterActivity")])
def test_no_rows_lost_or_duplicated(warehouse, table, entity):
    connection, summary = warehouse
    count = connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    assert count == summary["rows"][entity]["output"]


@pytest.mark.parametrize("fact, key", [
    ("FactTimeEntries", "date_key"), ("FactBilling", "invoice_date_key"),
    ("FactMatterActivity", "date_key")])
def test_every_fact_date_exists(warehouse, fact, key):
    connection, _ = warehouse
    missing = connection.execute(
        f"SELECT count(*) FROM {fact} WHERE {key} NOT IN (SELECT date_key FROM DimDate)")
    assert missing.fetchone()[0] == 0


@pytest.mark.parametrize("fact", ["FactTimeEntries", "FactBilling", "FactMatterActivity"])
def test_fact_client_matches_matter(warehouse, fact):
    connection, _ = warehouse
    wrong = connection.execute(
        f"SELECT count(*) FROM {fact} f JOIN DimMatter m USING (matter_key) "
        "WHERE f.client_key <> m.client_key")
    assert wrong.fetchone()[0] == 0


@pytest.mark.parametrize("name", QUERIES)
def test_dashboard_queries_return_rows(warehouse, name):
    connection, _ = warehouse
    for area in (None, "Litigation"):
        assert connection.execute(QUERIES[name], {"area": area}).fetchall()
