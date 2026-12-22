"""Load source CSVs into src, inbound CSVs into stg, then run validation.

python -m python.utilities.load data/raw
"""
import csv
import sys
import time
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from python.utilities.data_model import SOURCE
from python.utilities.sqlserver import connect

BATCH = 10_000


def convert(value, sql_type):
    """Turn CSV text into the Python type matching a src column."""
    if value == "":
        return None
    kind = sql_type.split("(")[0]
    if kind == "int" or kind == "bit":
        return int(value)
    if kind == "decimal":
        return Decimal(value)
    if kind == "date":
        return date.fromisoformat(value)
    if kind == "datetime2":
        return datetime.fromisoformat(value)
    return value


def read(path):
    with path.open(newline="", encoding="utf-8") as handle:
        yield from csv.DictReader(handle)


def insert(cursor, table, columns, rows):
    sql = (f"INSERT INTO {table} ({', '.join(columns)}) "
           f"VALUES ({', '.join('?' * len(columns))})")
    batch, total = [], 0
    for row in rows:
        batch.append(row)
        if len(batch) == BATCH:
            cursor.executemany(sql, batch)
            total, batch = total + len(batch), []
    if batch:
        cursor.executemany(sql, batch)
        total += len(batch)
    return total


def load(root):
    root = Path(root)
    connection = connect(autocommit=False)
    cursor = connection.cursor()
    cursor.fast_executemany = True
    for table, spec in SOURCE.items():  # parent tables come first
        started = time.perf_counter()
        columns = [c[0] for c in spec]
        rows = ([convert(r[c[0]], c[1]) for c in spec]
                for r in read(root / "source" / f"{table}.csv"))
        count = insert(cursor, f"src.{table}", columns, rows)
        connection.commit()
        print(f"src.{table}: {count} rows in {time.perf_counter() - started:.1f}s", flush=True)
    for table, spec in list(SOURCE.items())[1:]:
        columns = [c[0] for c in spec]
        rows = ([number, *(r[c] for c in columns)]
                for number, r in enumerate(read(root / "inbound" / f"{table}.csv"), 1))
        count = insert(cursor, f"stg.{table}", ["source_row", *columns], rows)
        connection.commit()
        print(f"stg.{table}: {count} rows", flush=True)
    connection.autocommit = True
    started = time.perf_counter()
    cursor.execute("EXEC etl.usp_validate_inbound")
    while cursor.nextset():
        pass
    print(f"etl.usp_validate_inbound: {time.perf_counter() - started:.1f}s")
    connection.close()


if __name__ == "__main__":
    load(sys.argv[1] if len(sys.argv) > 1 else "data/raw")
