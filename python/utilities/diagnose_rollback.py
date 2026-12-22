"""Temporary check for the known issue in the error-handling test. Prints facts only."""
from python.utilities.sqlserver import connect


def main():
    connection = connect()
    cursor = connection.cursor()

    def show(label, sql):
        try:
            print(label, [tuple(r) for r in cursor.execute(sql).fetchall()], flush=True)
        except Exception as error:
            print(label, "ERROR", error, flush=True)

    state = ("SELECT @@TRANCOUNT, @@OPTIONS & 2, "
             "(SELECT COUNT(*) FROM sys.check_constraints WHERE name = 'CK_test')")
    last_run = "SELECT TOP (1) run_id, status, error_message FROM etl.run_log ORDER BY run_id DESC"
    print("autocommit", connection.autocommit)
    show("start [trancount, implicit, constraint]", state)
    show("last run before", last_run)
    cursor.execute("ALTER TABLE etl.dq_issue WITH NOCHECK ADD CONSTRAINT CK_test CHECK (1 = 0)")
    show("after ALTER [trancount, implicit, constraint]", state)
    try:
        cursor.execute("EXEC etl.usp_validate_inbound")
        while cursor.nextset():
            pass
        print("procedure raised no error")
    except Exception as error:
        print("procedure error:", error)
    show("after EXEC [trancount, implicit, constraint]", state)
    show("last run after", last_run)
    cursor.execute("ALTER TABLE etl.dq_issue DROP CONSTRAINT IF EXISTS CK_test")
    connection.close()


if __name__ == "__main__":
    main()
