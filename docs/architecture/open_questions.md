# Design decisions

| Issue | Proposed resolution | Where |
|---|---|---|
| Matter has many attorneys | Team derived from time and activity | warehouse_design.md |
| Invoice client can disagree with matter | Reject (DQ7) | data_quality_rules.md |
| Invoices have no attorney | Report billable value of work | business_requirements.md |
| Utilization needs available hours | Assumed 1,800 annual target | business_requirements.md |
| No updated_at or delete tracking | Add to every source table | data dictionary |
| Bad data versus source constraints | Bad rows arrive by CSV into staging | data_flow.md |
| Incremental may not be faster | Report whatever is measured | Phase 9 |
