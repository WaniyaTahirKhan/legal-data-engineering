"""Run the warehouse check queries on SQLite with hand-made rows.

This tests the query logic. It does not validate anything on SQL Server.
"""
import sqlite3

import pytest

from python.utilities.build_model_docs import ROOT
from python.utilities.data_model import WAREHOUSE


@pytest.fixture
def db():
    con = sqlite3.connect(":memory:")
    con.execute("ATTACH ':memory:' AS dw")
    for table, cols in WAREHOUSE.items():
        con.execute(f"CREATE TABLE dw.{table} ({', '.join(c[0] for c in cols)})")
    # Client 1 moved on 2025-07-01 (two versions). Client 2 never changed.
    add(con, "DimClient", client_key=1, client_id=1,
        valid_from="1900-01-01", valid_to="2025-07-01")
    add(con, "DimClient", client_key=2, client_id=1,
        valid_from="2025-07-01", valid_to="9999-12-31")
    add(con, "DimClient", client_key=3, client_id=2,
        valid_from="1900-01-01", valid_to="9999-12-31")
    add(con, "DimMatter", matter_key=10, client_key=2)
    for day in ("2025-03-15", "2025-07-01"):
        add(con, "DimDate", date_key=int(day.replace("-", "")), full_date=day)
    yield con
    con.close()


def add(con, table, **row):
    marks = ", ".join("?" * len(row))
    con.execute(f"INSERT INTO dw.{table} ({', '.join(row)}) VALUES ({marks})",
                list(row.values()))


def run(con, name):
    return con.execute((ROOT / "sql/validation" / name).read_text()).fetchall()


def invoice(con, invoice_id, client_key, date_key):
    add(con, "FactBilling", invoice_id=invoice_id, client_key=client_key,
        matter_key=10, invoice_date_key=date_key)


def test_historical_and_boundary_versions_pass(db):
    invoice(db, 1, client_key=1, date_key=20250315)  # old version, old date
    invoice(db, 2, client_key=2, date_key=20250701)  # change date: new version
    assert run(db, "fact_client_consistency.sql") == []


def test_wrong_version_for_date_fails(db):
    invoice(db, 1, client_key=2, date_key=20250315)
    invoice(db, 2, client_key=1, date_key=20250701)  # valid_to is exclusive
    assert sorted(run(db, "fact_client_consistency.sql")) == [
        ("FactBilling", 1, "DQ10"), ("FactBilling", 2, "DQ10")]


@pytest.mark.parametrize("table,id_column", [
    ("FactTimeEntries", "time_entry_id"),
    ("FactBilling", "invoice_id"),
    ("FactMatterActivity", "activity_id"),
])
def test_different_client_fails_for_each_fact(db, table, id_column):
    date_column = "invoice_date_key" if table == "FactBilling" else "date_key"
    add(db, table, **{id_column: 7, "client_key": 3, "matter_key": 10,
                      date_column: 20250315})
    assert run(db, "fact_client_consistency.sql") == [(table, 7, "DQ9")]


@pytest.mark.parametrize("status,outstanding,paid_key,fails", [
    ("Paid", 0, 20250701, False),
    ("Pending", 100, -1, False),
    ("Overdue", 100, -1, False),
    ("Paid", 100, 20250701, True),
    ("Pending", 0, -1, True),
    ("Paid", 0, -1, True),
    ("Overdue", 100, 20250701, True),
])
def test_outstanding_amount_follows_status(db, status, outstanding, paid_key, fails):
    add(db, "FactBilling", invoice_id=1, invoice_amount=100,
        payment_status=status, outstanding_amount=outstanding,
        payment_date_key=paid_key)
    assert bool(run(db, "billing_consistency.sql")) == fails
