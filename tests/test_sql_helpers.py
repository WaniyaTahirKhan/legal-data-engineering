from datetime import date
from decimal import Decimal

from python.utilities.load import convert
from python.utilities.sqlserver import ROOT, SCRIPTS, batches


def test_batches_split_only_on_go_lines():
    script = "SELECT 'GO';\nGO\n\nSELECT 2;\n  go  \n"
    assert batches(script) == ["SELECT 'GO';", "SELECT 2;"]


def test_every_script_is_deployed():
    folders = ["source_schema", "staging", "warehouse", "stored_procedures"]
    on_disk = {p.relative_to(ROOT).as_posix()
               for f in folders for p in (ROOT / "sql" / f).glob("*.sql")}
    assert on_disk == set(SCRIPTS)


def test_csv_values_convert_to_column_types():
    assert convert("", "date") is None
    assert convert("7", "int") == 7
    assert convert("10.50", "decimal(9,2)") == Decimal("10.50")
    assert convert("2026-01-02", "date") == date(2026, 1, 2)
    assert convert(" x ", "nvarchar(10)") == " x "
