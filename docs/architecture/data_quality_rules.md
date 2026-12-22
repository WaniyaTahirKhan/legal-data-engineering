# Data quality rules (to implement and test)

| ID | Check | Action |
|---|---|---|
| DQ1 | Duplicate business key | Keep the SQL Server row, else the latest updated_at; reject others |
| DQ2 | Missing required key, date or amount | Reject |
| DQ3 | Missing industry or location | Load as "Unknown", flag |
| DQ4 | Extra spaces or inconsistent casing | Repair |
| DQ5 | Unparseable or impossible date | Reject |
| DQ6 | Reference to a missing parent | Reject |
| DQ7 | Invoice client differs from matter client | Reject |
| DQ8 | Value outside allowed range or list | Reject |
| DQ9 | Fact and its matter resolve to different client_id | Fail the run |
| DQ10 | Fact's client version not valid on the transaction date | Fail the run |
| DQ11 | outstanding_amount or payment date disagrees with payment_status | Fail the run |

DQ9 to DQ11 are warehouse checks in `sql/validation/`. They are tested on SQLite
with hand-made rows and have not run on SQL Server or on generated data.

A rejected parent causes its children to be rejected under DQ6.
