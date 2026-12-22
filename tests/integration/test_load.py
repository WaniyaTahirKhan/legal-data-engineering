"""Loaded data must reconcile with the CSV files it came from."""
import csv
from decimal import Decimal

import pytest

from python.utilities.data_model import SOURCE


def read(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


@pytest.mark.parametrize("table", SOURCE)
def test_source_row_counts(cursor, data_dir, table):
    expected = len(read(data_dir / "source" / f"{table}.csv"))
    assert cursor.execute(f"SELECT COUNT(*) FROM src.{table}").fetchval() == expected


@pytest.mark.parametrize("table", list(SOURCE)[1:])
def test_staging_row_counts(cursor, data_dir, table):
    expected = len(read(data_dir / "inbound" / f"{table}.csv"))
    assert cursor.execute(f"SELECT COUNT(*) FROM stg.{table}").fetchval() == expected


@pytest.mark.parametrize("table,column", [
    ("Invoice", "invoice_amount"), ("TimeEntry", "hours_worked"),
    ("TimeEntry", "billing_rate")])
def test_totals_match_to_the_cent(cursor, data_dir, table, column):
    expected = sum(Decimal(r[column]) for r in read(data_dir / "source" / f"{table}.csv"))
    assert cursor.execute(f"SELECT SUM({column}) FROM src.{table}").fetchval() == expected


@pytest.mark.parametrize("query", [
    """SELECT COUNT(*) FROM src.TimeEntry t JOIN src.Matter m ON m.matter_id = t.matter_id
       WHERE t.entry_date < m.open_date OR t.entry_date > m.close_date""",
    """SELECT COUNT(*) FROM (SELECT attorney_id FROM src.TimeEntry
       GROUP BY attorney_id, entry_date HAVING SUM(hours_worked) > 14) x""",
], ids=["time outside matter period", "attorney day over 14 hours"])
def test_business_rules(cursor, query):
    assert cursor.execute(query).fetchval() == 0
