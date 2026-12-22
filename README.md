# Enterprise Legal Data Integration & Cloud Data Warehouse

Portfolio project for a **fictional** law firm. All data is synthetic.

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
Python, SQL Server, SSIS, Azure Data Factory, Microsoft Fabric / OneLake, Power BI, Git.

## Status
| Phase | Status |
|---|---|
| 1 Environment and repository | Skeleton built; your machine not yet checked |
| 2 Requirements and data modeling | Drafted; schema not yet validated on SQL Server |
| 3 Synthetic data generation | Built and tested in Python; [results](docs/testing/phase3_results.md) |
| 4 SQL Server source database | Written; [not yet executed](docs/testing/phase4_sqlserver.md) |
| 5-11 SSIS through portfolio write-up | Not started |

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
