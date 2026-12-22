"""Bad rows must be refused by SQL Server. Every change is rolled back."""
import pytest

# Each statement changes one loaded row into an invalid state.
INVALID = {
    "duplicate primary key": "INSERT INTO src.Client SELECT TOP (1) * FROM src.Client",
    "missing parent": "UPDATE TOP (1) src.TimeEntry SET matter_id = 999999999",
    "negative hours": "UPDATE TOP (1) src.TimeEntry SET hours_worked = -1",
    "over 24 hours": "UPDATE TOP (1) src.TimeEntry SET hours_worked = 25",
    "unknown status": "UPDATE TOP (1) src.Client SET client_status = 'Unknown'",
    "closed without date": """UPDATE TOP (1) src.Matter
        SET matter_status = 'Closed', close_date = NULL""",
    "paid without date": """UPDATE TOP (1) src.Invoice
        SET payment_status = 'Paid', payment_date = NULL""",
    "invoice client differs from matter": """UPDATE i SET client_id =
        (SELECT MIN(client_id) FROM src.Client WHERE client_id <> i.client_id)
        FROM src.Invoice i WHERE i.invoice_id = 1""",
}


@pytest.mark.parametrize("statement", INVALID.values(), ids=INVALID.keys())
def test_invalid_change_is_rejected(cursor, statement):
    import pyodbc

    with pytest.raises(pyodbc.IntegrityError):
        cursor.execute(statement)


def test_update_refreshes_updated_at(cursor):
    before = cursor.execute(
        "SELECT updated_at FROM src.Client WHERE client_id = 1").fetchval()
    cursor.execute("UPDATE src.Client SET location = N'Boston, MA' WHERE client_id = 1")
    after = cursor.execute(
        "SELECT updated_at FROM src.Client WHERE client_id = 1").fetchval()
    assert after != before
