# Warehouse design

Diagram: [warehouse schema](../erd/warehouse_schema.md)

## Grain
| Fact | One row is | Type |
|---|---|---|
| FactTimeEntries | one time entry | Transaction |
| FactBilling | one invoice, updated when paid | Accumulating snapshot |
| FactMatterActivity | one activity event | Transaction (event) |

## SCD strategy
| Dimension | Type | Notes |
|---|---|---|
| DimClient | 2 | New version on industry, location or status; name and client_since overwrite all versions |
| DimAttorney | 2 | New version on practice area, office, rate or status; name and hire_date overwrite |
| DimMatter | 1 | Overwritten. No reporting need for matter history has been identified |
| DimPracticeArea | 1 | Overwritten |
| DimDate | 0 | Never changes |

## Version resolution
- A fact takes the version where `valid_from <= transaction date < valid_to`. The
  transaction date is entry_date, invoice_date or the date of activity_date.
- A payment does not move an invoice to a newer version.
- `valid_from` is the date of the source `updated_at` that carried the change. That
  is when it was recorded, which may differ from when it took effect. Several
  changes on one day collapse into the last one.
- History begins at the first load; earlier facts resolve to the first version.

## Keys on DimMatter
`client_key` and `lead_attorney_key` point to the **current** version. When a client
or attorney gets a new version, the load must repoint affected matters even though
the matter's own `updated_at` has not changed. Load order: practice area and date,
client, attorney, matter, then facts.

## Why facts keep client_key
It preserves the client version in force on the transaction date, which DimMatter
cannot. `sql/validation/fact_client_consistency.sql` checks that the fact and its
matter resolve to the same natural `client_id`.

## Schema shape
A star around each fact, with snowflake links from DimMatter and DimAttorney.
The matter team is whoever recorded time or activity on it.

## Power BI relationships
Active: DimDate to date_key and invoice_date_key; DimClient, DimMatter and
DimAttorney to the facts; DimPracticeArea to DimMatter.

Inactive, switched on per measure with `USERELATIONSHIP`:

| Relationship | Needed for |
|---|---|
| FactBilling.payment_date_key to DimDate | Amounts by payment date |
| DimMatter.client_key to DimClient | Matter counts by client |
| DimMatter.lead_attorney_key to DimAttorney | Matter counts or billing by lead attorney |
| DimAttorney.practice_area_key to DimPracticeArea | Attorney counts by practice area |
| DimMatter.open_date to DimDate.full_date | Matters opened by period |
| DimMatter.close_date to DimDate.full_date | Matters closed by period |

Example (DAX, not yet run):

```dax
Matters by Client =
CALCULATE(
    COUNTROWS(DimMatter),
    USERELATIONSHIP(DimMatter[client_key], DimClient[client_key])
)
```

Because matters point to current versions, group these measures by client or
attorney identity or current attributes. Older versions show no matters.

## Outstanding amount
0 if payment_status is Paid, otherwise invoice_amount. There are no partial
payments or payments table.

## Deletes
A soft-deleted transaction is removed from its fact; dimension rows are kept.

## Where it lives and validation status
The SQL Server `dw` schema is the implementation to be built and tested; the Fabric
Gold layer mirrors it. **The schema is not yet validated.** Table scripts do not
exist, and no keys or relationships have been checked on SQL Server. That is a
milestone for the warehouse phase: run the scripts, then compare `sys.foreign_keys`
and `sys.key_constraints` with the model.
