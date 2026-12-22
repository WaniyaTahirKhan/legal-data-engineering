"""Generate data, run the ETL and load the DuckDB warehouse.

python -m python.warehouse.build [--scale 1.0]
"""
import argparse
import tempfile
from pathlib import Path

import duckdb

from python.generators.run import build as generate
from python.transformations.etl import run as run_etl
from python.validation.rules import ORDER

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "legal_warehouse.duckdb"
ENTITIES = ["PracticeArea", *ORDER]


def load(processed, database):
    """Replace the database with a fresh load of the ETL output."""
    database = Path(database)
    database.parent.mkdir(parents=True, exist_ok=True)
    database.unlink(missing_ok=True)
    connection = duckdb.connect(str(database))
    for entity in ENTITIES:
        path = str(Path(processed) / f"{entity}.csv").replace("'", "''")
        connection.execute(
            f"CREATE TEMP VIEW raw_{entity} AS "
            f"SELECT * FROM read_csv('{path}', header=true, all_varchar=true)")
    connection.execute((ROOT / "sql/analytics/build_warehouse.sql").read_text())
    connection.close()


def build(scale=1.0, database=DATABASE):
    with tempfile.TemporaryDirectory() as temp:
        raw, processed = Path(temp) / "raw", Path(temp) / "processed"
        generate(raw, scale=scale)
        summary = run_etl(raw, processed)
        load(processed, database)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=float, default=1.0)
    summary = build(parser.parse_args().scale)
    print(f"Loaded {summary['total_output_rows']:,} rows into {DATABASE}")
