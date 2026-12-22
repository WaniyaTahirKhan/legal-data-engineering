# Phase 4: SQL Server on GitHub Actions

**Status: not yet executed. No SQL Server validation has passed.**

Checked without a server: T-SQL parses (sqlfluff, tsql dialect), the workflow lints
(actionlint) and unit tests pass. Parsing does not prove the scripts run.

## First push
Create an empty **public** repository on GitHub named `legal-data-engineering`
(no README or license), then in the project folder on your Mac:

```bash
brew install gh && gh auth login        # once; handles the workflow permission
git add .
git status                              # confirm .env and data/raw are absent
git commit -m "Phases 1-4: design, data generator, SQL Server CI"
git remote add origin https://github.com/YOUR-USERNAME/legal-data-engineering.git
git push -u origin main
```

The push starts a small-data run.

## Run manually
Repository > **Actions** > **SQL Server integration** > **Run workflow**, then choose
0.02, 0.2 or 1.0 (full volume).

## Inspect
| Where | What you see |
|---|---|
| Run summary page | Test counts, server version, row counts, issues by rule |
| Job `integration` | Each step's log; start with the first red step |
| Artifacts | `summary.md`, JUnit XML, deploy, load, test and SQL Server logs |

Artifacts expire. After a passing run, record the run link, commit and summary here.
Logs in a public repository are visible to others. The database password is random,
masked and discarded with the runner.

## What a passing run would show
- Scripts create the database, schemas and tables; columns, primary keys and foreign
  keys match `python/utilities/data_model.py`.
- Invalid changes are refused; loaded counts and totals match the CSV files.
- The T-SQL rules flag exactly the manifest rows, rerun identically and log failures.

It would not cover warehouse loading, SSIS, Azure Data Factory or Fabric.
