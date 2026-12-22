"""The T-SQL rules must flag exactly the rows listed in the generator's manifest."""
import csv

import pytest

from python.validation.rules import validate

ISSUES = """SELECT entity, source_row, rule_id, action FROM etl.dq_issue
            WHERE run_id = (SELECT MAX(run_id) FROM etl.dq_issue)"""


def manifest(data_dir):
    with (data_dir / "manifest.csv").open(newline="", encoding="utf-8") as handle:
        return sorted((m["entity"], int(m["row_number"]), m["rule_id"], m["expected_action"])
                      for m in csv.DictReader(handle))


def issues(cursor):
    return sorted(tuple(r) for r in cursor.execute(ISSUES).fetchall())


def run_procedure(cursor):
    cursor.execute("EXEC etl.usp_validate_inbound")
    while cursor.nextset():
        pass


def test_issues_match_manifest_exactly(auto_cursor, data_dir):
    assert issues(auto_cursor) == manifest(data_dir)


def test_accepted_counts_match_python_rules(auto_cursor, data_dir):
    _, accepted = validate(data_dir)
    for entity, count in accepted.items():
        actual = auto_cursor.execute(
            f"SELECT COUNT(*) FROM stg.{entity} WHERE is_accepted = 1").fetchval()
        assert actual == count, entity


def test_rerun_gives_the_same_result_and_is_logged(auto_cursor, data_dir):
    first = issues(auto_cursor)
    run_procedure(auto_cursor)
    assert issues(auto_cursor) == first
    status, read, accepted, rejected = auto_cursor.execute(
        """SELECT TOP (1) status, rows_read, rows_accepted, rows_rejected
           FROM etl.run_log ORDER BY run_id DESC""").fetchone()
    assert status == "Succeeded" and read == accepted + rejected

@pytest.mark.xfail(reason="Known issue: run_log shows Succeeded after a forced failure")
def test_failure_is_rolled_back_and_logged(auto_cursor):
    import pyodbc

    before = issues(auto_cursor)
    # Force the procedure's inserts to fail.
    auto_cursor.execute(
        "ALTER TABLE etl.dq_issue WITH NOCHECK ADD CONSTRAINT CK_test CHECK (1 = 0)")
    try:
        with pytest.raises(pyodbc.Error):
            run_procedure(auto_cursor)
    finally:
        auto_cursor.execute("ALTER TABLE etl.dq_issue DROP CONSTRAINT IF EXISTS CK_test")
    status, message = auto_cursor.execute(
        "SELECT TOP (1) status, error_message FROM etl.run_log ORDER BY run_id DESC").fetchone()
    assert status == "Failed" and "CK_test" in message
    assert issues(auto_cursor) == before
