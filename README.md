# Enterprise Legal Data Integration & Cloud Data Warehouse

Portfolio project for a **fictional** law firm. All data is synthetic.

## Dashboard
Streamlit on a DuckDB star schema built from the Python ETL output. All data is synthetic.

![Law firm analytics dashboard](docs/images/dashboard.png)

Run it (Python 3.11+): `sh run_dashboard.sh`

**Working today:** synthetic data generator → validation and Python ETL (446,216 output rows at full volume) → DuckDB warehouse (5 dimensions, 3 facts, initial full load) → Streamlit dashboard. A SQL Server source database and validation procedure also run in GitHub Actions.

**Design only, not built:** SSIS, Azure Data Factory, Microsoft Fabric / OneLake, Power BI, incremental loads and SCD2 history.

## Business problem
Client, matter, attorney, billing, time-entry and activity data is fragmented,
duplicated and consolidated by hand, with limited history and slow reporting.

## Objectives
Integrate the sources, clean them, keep history in a dimensional warehouse and
report on billing, attorney productivity, matters and clients.

## Target architecture (design, not yet built)
```mermaid
flowchart LR
  G[Python generator] --> S[(SQL Server: LegalOperations)]
  G --> F[CSV files]
  S --> I[SSIS / ADF]
  F --> I
  I --> B[Bronze] --> SV[Silver] --> GD[Gold] --> W[(Dimensional warehouse)] --> P[Power BI]
```

## Stack
Used: Python, DuckDB, Streamlit, SQL Server, T-SQL, GitHub Actions, pytest, Git.

## Status
| Area | Status |
|---|---|
| Requirements, data model, mappings, lineage | Documented |
| Synthetic data and data-quality rules | Built and tested; [results](docs/testing/phase3_results.md) |
| Python ETL | Built and tested; full load only |
| DuckDB warehouse | Built and tested; one version per dimension row |
| Streamlit dashboard | Built; runs locally |
| SQL Server source database | Runs in GitHub Actions on a 2% sample; one error-handling test is a [known issue](tests/integration/test_procedures.py) |
| SSIS, Data Factory, Fabric, Power BI, performance benchmarks | Not built |

## Data sources, data model, ETL workflow
- [Business requirements](docs/business_requirements.md)
- [Source ERD](docs/erd/source_erd.md) and [warehouse schema](docs/erd/warehouse_schema.md)
- [Warehouse design](docs/architecture/warehouse_design.md)
- [Data flow and lineage](docs/architecture/data_flow.md)
- [Data quality rules](docs/architecture/data_quality_rules.md)
- [Data dictionary](docs/data_dictionary/data_dictionary.md) and [source-to-target mapping](docs/source_to_target/source_to_target.csv)

## Data
See [synthetic data](docs/data_generation.md). A small sample is in `data/sample/`.

## Testing and results
`pytest` covers the environment check and the consistency of the data model,
and runs the warehouse check queries on SQLite (not SQL Server). Data generation results are recorded; no pipeline results exist yet.

## Setup (macOS)
```bash
python3 python/utilities/check_environment.py
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

SQL Server runs in GitHub Actions on x86-64; see [how to run it](docs/testing/phase4_sqlserver.md).
`docker-compose.yml` is an optional, untested local alternative.

## Screenshots and diagrams
None yet.
