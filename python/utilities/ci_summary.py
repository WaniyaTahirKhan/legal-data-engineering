"""Write a readable Markdown summary of a CI run to results/summary.md."""
import xml.etree.ElementTree as ET
from pathlib import Path

from python.utilities.sqlserver import connect

RESULTS = Path("results")


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(v) for v in row) + " |" for row in rows]


def main():
    lines = ["# SQL Server integration run", "", "## Tests"]
    for report in sorted(RESULTS.glob("*.xml")):
        suite = ET.parse(report).getroot().find("testsuite")
        counts = {k: suite.get(k) for k in ("tests", "failures", "errors", "skipped", "time")}
        lines.append(f"- {report.stem}: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    try:
        cursor = connect().cursor()
        lines += ["", "## Server", cursor.execute("SELECT @@VERSION").fetchval().splitlines()[0]]
        lines += ["", "## Row counts"] + table(["table", "rows"], cursor.execute("""
            SELECT s.name + '.' + t.name, SUM(p.rows)
            FROM sys.tables t
            JOIN sys.schemas s ON s.schema_id = t.schema_id
            JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
            WHERE s.name IN ('src', 'stg')
            GROUP BY s.name, t.name ORDER BY 1""").fetchall())
        lines += ["", "## Data quality issues (latest run)"] + table(
            ["rule", "action", "rows"], cursor.execute("""
            SELECT rule_id, action, COUNT(*) FROM etl.dq_issue
            WHERE run_id = (SELECT MAX(run_id) FROM etl.dq_issue)
            GROUP BY rule_id, action ORDER BY rule_id""").fetchall())
    except Exception as error:  # still report the tests when the database is unusable
        lines += ["", f"Database details unavailable: {type(error).__name__}"]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
