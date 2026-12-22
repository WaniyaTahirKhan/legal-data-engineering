"""Run the warehouse check queries on SQL Server with a few crafted rows."""
import pytest

from python.utilities.sqlserver import ROOT


def query(name):
    return (ROOT / "sql/validation" / name).read_text()


@pytest.fixture
def keys(cursor):
    """One client with two versions, another client, and a matter. Rolled back."""
    def insert(sql, *values):
        return cursor.execute(sql, *values).fetchval()

    client = """INSERT INTO dw.DimClient (client_id, client_name, industry, location,
                client_since, client_status, valid_from, valid_to, is_current)
                OUTPUT INSERTED.client_key
                VALUES (?, N'Test', N'Energy', N'Boston, MA', '2020-01-01', 'Active', ?, ?, ?)"""
    result = {"old": insert(client, 1, "1900-01-01", "2025-07-01", 0),
              "new": insert(client, 1, "2025-07-01", "9999-12-31", 1),
              "other": insert(client, 2, "1900-01-01", "9999-12-31", 1)}
    area = insert("""INSERT INTO dw.DimPracticeArea (practice_area, practice_group)
                     OUTPUT INSERTED.practice_area_key VALUES (N'Tax', N'Advisory')""")
    attorney = insert("""INSERT INTO dw.DimAttorney (attorney_id, attorney_name,
        practice_area_key, office_location, hourly_rate, hire_date, employment_status,
        valid_from, valid_to, is_current) OUTPUT INSERTED.attorney_key
        VALUES (1, N'Test', ?, N'Boston', 500, '2015-01-01', 'Active',
                '1900-01-01', '9999-12-31', 1)""", area)
    result["matter"] = insert("""INSERT INTO dw.DimMatter (matter_id, practice_area_key,
        client_key, lead_attorney_key, matter_type, matter_status, open_date)
        OUTPUT INSERTED.matter_key VALUES (1, ?, ?, ?, N'Advisory', 'Open', '2025-01-01')""",
        area, result["new"], attorney)
    cursor.execute("""INSERT INTO dw.DimDate VALUES
        (-1, '1900-01-01', 1900, 1, 1, 'January', 1),
        (20250315, '2025-03-15', 2025, 1, 3, 'March', 0)""")
    return result


def add_invoice(cursor, keys, client, status="Pending", outstanding=100):
    cursor.execute("""INSERT INTO dw.FactBilling (invoice_id, invoice_date_key,
        payment_date_key, matter_key, client_key, invoice_amount, payment_status,
        outstanding_amount) VALUES (1, 20250315, -1, ?, ?, 100, ?, ?)""",
        keys["matter"], keys[client], status, outstanding)


@pytest.mark.parametrize("client,expected", [("old", None), ("new", "DQ10"), ("other", "DQ9")])
def test_client_consistency(cursor, keys, client, expected):
    add_invoice(cursor, keys, client)
    found = [tuple(r) for r in cursor.execute(query("fact_client_consistency.sql")).fetchall()]
    assert found == ([] if expected is None else [("FactBilling", 1, expected)])


def test_outstanding_amount_is_enforced(cursor, keys):
    import pyodbc

    with pytest.raises(pyodbc.IntegrityError):
        add_invoice(cursor, keys, "old", outstanding=0)


def test_billing_consistency_passes_for_valid_row(cursor, keys):
    add_invoice(cursor, keys, "old")
    assert cursor.execute(query("billing_consistency.sql")).fetchall() == []
