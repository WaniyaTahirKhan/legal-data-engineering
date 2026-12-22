# Business requirements

A fictional law firm needs one trusted place to report on billing, attorney
productivity, matters and clients. All data is synthetic.

## Requirements
| ID | Requirement |
|---|---|
| BR1 | Integrate client, attorney, matter, time, invoice and activity data from SQL Server and CSV files |
| BR2 | Reject or repair bad records, keeping each rejected row with its reason |
| BR3 | Keep history of selected client and attorney attributes |
| BR4 | Load only new or changed records, with a full refresh available |
| BR5 | Reconcile row counts and financial totals from source to warehouse |
| BR6 | Log every pipeline run: times, rows read, loaded, rejected, status |

## Metric definitions
| Metric | Definition |
|---|---|
| Total billed revenue | Sum of invoice_amount |
| Monthly billing trend | Total billed revenue by invoice month |
| Outstanding amount | Sum of outstanding_amount (Pending and Overdue) |
| Payment status | Invoice count and amount by payment_status |
| Billable hours | Sum of hours_worked where Billable |
| Billable value by attorney | Sum of billable_amount. Reported as "revenue by attorney", but it is value of work, not cash billed |
| Utilization | Billable hours / (1,800 x available FTE years); formula below |
| Workload | Open matters and hours per attorney |
| Active / closed matters | Matter count by matter_status |
| Matter lifecycle | Matters opened and closed by month; days from open to close |
| Client distribution | Client count by industry and location (current versions) |
| Matter volume and revenue by client | Matter count and total billed revenue per client |

## Utilization formula

    utilization = billable hours / (1,800 x sum of FTE years)
    FTE years per attorney = days in the period on or after hire_date / 365

- Active and On Leave attorneys only. Departed attorneys are excluded from both
  numerator and denominator because no departure date is recorded.
- On Leave attorneys count as fully available because no leave dates are recorded.
- 1,800 billable hours a year is an assumed target, not an industry standard.
- Reference implementation: `python/validation/metrics.py`.

## Out of scope
Partial payments, write-offs, multiple currencies, trust accounting, real client data.
