from python.utilities.build_model_docs import ROOT, outputs
from python.utilities.data_model import (INACTIVE_RELATIONSHIPS, SCD_STRATEGY,
                                         SOURCE, WAREHOUSE)


def columns(model, table):
    return {c[0]: c for c in model[table]}


def test_column_names_are_unique():
    for model in (SOURCE, WAREHOUSE):
        for table in model:
            assert len(columns(model, table)) == len(model[table]), table


def test_foreign_keys_point_to_primary_keys_of_same_type():
    for model in (SOURCE, WAREHOUSE):
        for table, cols in model.items():
            for name, sql_type, key, _, _ in cols:
                if key.startswith("FK:"):
                    parent, column = key[3:].split(".")
                    target = columns(model, parent)[column]
                    assert target[2] == "PK", (table, name)
                    assert target[1] == sql_type, (table, name)


def test_warehouse_sources_exist():
    for table, cols in WAREHOUSE.items():
        for name, _, _, source, rule in cols:
            if source:
                src_table, src_column = source.split(".")
                assert src_column in columns(SOURCE, src_table), (table, name)
            else:
                assert rule, (table, name)


def test_every_source_table_supports_incremental_load():
    for table in SOURCE:
        assert {"updated_at", "is_deleted"} <= set(columns(SOURCE, table))


def test_dimmatter_uses_surrogate_keys_only():
    names = set(columns(WAREHOUSE, "DimMatter"))
    assert {"client_key", "lead_attorney_key"} <= names
    assert not names & {"client_id", "client_name", "lead_attorney_id",
                        "lead_attorney_name"}


def test_every_fact_keeps_client_key():
    for table in WAREHOUSE:
        if table.startswith("Fact"):
            assert {"client_key", "matter_key"} <= set(columns(WAREHOUSE, table))


def test_scd_strategy_matches_columns():
    assert SCD_STRATEGY["DimClient"] == 2 and SCD_STRATEGY["DimMatter"] == 1
    for table, scd_type in SCD_STRATEGY.items():
        assert ("valid_from" in columns(WAREHOUSE, table)) == (scd_type == 2)


def test_active_relationships_give_one_filter_path():
    children = {}
    for table, cols in WAREHOUSE.items():
        for name, _, key, _, _ in cols:
            if key.startswith("FK:") and (table, name) not in INACTIVE_RELATIONSHIPS:
                children.setdefault(key[3:].split(".")[0], []).append(table)

    def reachable(start):
        for child in children.get(start, []):
            yield child
            yield from reachable(child)

    for table in WAREHOUSE:
        found = list(reachable(table))
        assert len(found) == len(set(found)), table


def test_generated_docs_are_current():
    for path, text in outputs().items():
        assert (ROOT / path).read_text() == text, f"regenerate {path}"
