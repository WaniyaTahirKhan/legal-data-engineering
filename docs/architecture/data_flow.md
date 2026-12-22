# Data flow and lineage (design)

```mermaid
flowchart TB
  subgraph Sources
    DB[(SQL Server src)]
    CSV[CSV inbound files]
  end
  subgraph Local["SQL Server ETL (SSIS, with Python/SQL equivalents)"]
    STG[(stg: loosely typed)] --> VAL{Validate}
    VAL -->|fail| REJ[(etl.dq_issue)]
    VAL -->|pass| DW[(dw star schema)]
  end
  subgraph Cloud["Azure / Fabric (definitions, not deployed)"]
    ADF[ADF or Fabric Data Factory] --> BR[Bronze]
    BR --> SI[Silver: notebooks, Dataflow] --> GO[Gold]
  end
  DB --> STG
  CSV --> STG
  DB --> ADF
  CSV --> ADF
  DW --> PBI[Power BI]
  GO -.-> PBI
  DW -.-> LOG[(etl.run_log)]
```

## Source roles
SQL Server holds the valid records for all six entities. CSV inbound files carry
new records plus the deliberately corrupted ones. When both supply the same
business key, SQL Server wins and the CSV row is rejected as a duplicate.

## Lineage
| Source | Staging / Bronze | Silver | Warehouse / Gold |
|---|---|---|---|
| PracticeArea | practice_area | practice_area | DimPracticeArea |
| Client | client | client | DimClient, DimMatter.client_key |
| Attorney | attorney | attorney | DimAttorney, DimMatter.lead_attorney_key |
| Matter | matter | matter | DimMatter, client_key on time and activity facts |
| TimeEntry | time_entry | time_entry | FactTimeEntries |
| Invoice | invoice | invoice | FactBilling |
| MatterActivity | matter_activity | matter_activity | FactMatterActivity |

Column level: [source_to_target.csv](../source_to_target/source_to_target.csv)

## Incremental loading
Each run reads `updated_at > last_watermark AND updated_at <= run_start`, and
advances the watermark only after the load succeeds. Loads upsert on business key,
so a rerun does not duplicate rows. A transaction that commits late with an older
timestamp can be missed; a periodic full reconciliation covers this.
