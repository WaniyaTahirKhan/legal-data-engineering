"""Compare what SQL Server actually created with python/utilities/data_model.py."""
import pytest

from python.utilities.data_model import SOURCE, WAREHOUSE

MODELS = [("src", SOURCE), ("dw", WAREHOUSE)]
FACT_KEYS = {"FactTimeEntries": "time_entry_id", "FactBilling": "invoice_id",
             "FactMatterActivity": "activity_id"}


def type_name(name, max_length, precision, scale):
    if name in ("nvarchar", "varchar"):
        return f"{name}({max_length // 2 if name == 'nvarchar' else max_length})"
    if name == "decimal":
        return f"decimal({precision},{scale})"
    if name == "datetime2":
        return f"datetime2({scale})"
    return name


@pytest.mark.parametrize("schema,model", MODELS)
def test_tables_and_columns_match_model(cursor, schema, model):
    actual = {}
    for table, column, *kind in cursor.execute("""
            SELECT t.name, c.name, y.name, c.max_length, c.precision, c.scale
            FROM sys.tables t
            JOIN sys.columns c ON c.object_id = t.object_id
            JOIN sys.types y ON y.user_type_id = c.user_type_id
            WHERE t.schema_id = SCHEMA_ID(?)""", schema).fetchall():
        actual.setdefault(table, {})[column] = type_name(*kind)
    expected = {t: {c[0]: c[1].replace(" ", "") for c in cols} for t, cols in model.items()}
    assert actual == expected


@pytest.mark.parametrize("schema,model", MODELS)
def test_primary_keys_match_model(cursor, schema, model):
    actual = {(r[0], r[1]) for r in cursor.execute("""
        SELECT t.name, c.name
        FROM sys.key_constraints k
        JOIN sys.tables t ON t.object_id = k.parent_object_id
        JOIN sys.index_columns i ON i.object_id = t.object_id AND i.index_id = k.unique_index_id
        JOIN sys.columns c ON c.object_id = t.object_id AND c.column_id = i.column_id
        WHERE k.type = 'PK' AND t.schema_id = SCHEMA_ID(?)""", schema).fetchall()}
    expected = {(t, c[0]) for t, cols in model.items() for c in cols if c[2] == "PK"}
    if schema == "dw":
        expected |= set(FACT_KEYS.items())
    assert actual == expected


@pytest.mark.parametrize("schema,model", MODELS)
def test_foreign_keys_match_model_and_are_trusted(cursor, schema, model):
    keys = {}
    for name, child, column, parent, parent_column, disabled, untrusted in cursor.execute("""
            SELECT f.name, ct.name, cc.name, pt.name, pc.name, f.is_disabled, f.is_not_trusted
            FROM sys.foreign_keys f
            JOIN sys.foreign_key_columns x ON x.constraint_object_id = f.object_id
            JOIN sys.tables ct ON ct.object_id = f.parent_object_id
            JOIN sys.columns cc ON cc.object_id = ct.object_id AND cc.column_id = x.parent_column_id
            JOIN sys.tables pt ON pt.object_id = f.referenced_object_id
            JOIN sys.columns pc ON pc.object_id = pt.object_id AND pc.column_id = x.referenced_column_id
            WHERE ct.schema_id = SCHEMA_ID(?)
            ORDER BY f.name, x.constraint_column_id""", schema).fetchall():
        assert not disabled and not untrusted, name
        keys.setdefault(name, []).append((child, column, parent, parent_column))
    single = {columns[0] for columns in keys.values() if len(columns) == 1}
    composite = [columns for columns in keys.values() if len(columns) > 1]
    expected = {(t, c[0], *c[2][3:].split("."))
                for t, cols in model.items() for c in cols if c[2].startswith("FK:")}
    assert single == expected
    assert composite == ([[("Invoice", "matter_id", "Matter", "matter_id"),
                           ("Invoice", "client_id", "Matter", "client_id")]]
                         if schema == "src" else [])
