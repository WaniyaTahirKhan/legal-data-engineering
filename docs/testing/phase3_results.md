# Data generation results (2026-12-22)

Seed 42, Linux cloud workspace, Python 3.13. Not yet run on macOS; no database involved.
The validator and generator share an author and settings, so agreement shows
consistency, not independent verification.

## Row counts
```
{
  "seed": 42,
  "scale": 1.0,
  "source_rows": {
    "PracticeArea": 8,
    "Client": 5000,
    "Attorney": 500,
    "Matter": 10000,
    "TimeEntry": 350000,
    "Invoice": 50000,
    "MatterActivity": 25000
  },
  "inbound_rows": {
    "Client": 150,
    "Attorney": 17,
    "Matter": 300,
    "TimeEntry": 10500,
    "Invoice": 1500,
    "MatterActivity": 750
  },
  "corrupted_rows_by_rule": {
    "DQ1": 1278,
    "DQ2": 1278,
    "DQ3": 28,
    "DQ4": 1275,
    "DQ5": 1275,
    "DQ6": 2261,
    "DQ7": 143,
    "DQ8": 1274
  }
}
```

## Validator on full inbound files
```
accepted new rows: {'Client': 92, 'Attorney': 7, 'Matter': 133, 'TimeEntry': 4500, 'Invoice': 643, 'MatterActivity': 333}
issues by rule: {'DQ1': 1278, 'DQ2': 1278, 'DQ3': 28, 'DQ4': 1275, 'DQ5': 1275, 'DQ6': 2261, 'DQ7': 143, 'DQ8': 1274}
```

## All tests, small scale
```
.....................................                                    [100%]
37 passed in 0.72s
```

## Generator tests, full volume
```
............                                                             [100%]
12 passed in 55.51s
```

## Utilization and billing
```
utilization=91.5%
billable_hours_counted=790,278
fte_years=480.0
avg_billable_hours_per_fte=1,646
billable_value=548,545,388
invoiced=483,382,449 (88.1% of billable value)
invoice status {'Paid': 41861, 'Pending': 4914, 'Overdue': 3225}
accepted inbound time entries: max hours per attorney-day 14.0
```

## Distributions
```
hours per attorney-year {'p10': 1701.44, 'p50': 2011.25, 'p90': 2267.46, 'p99': 2425.46, 'max': 2594.2}
hours per attorney-day {'p10': 2.0, 'p50': 7.3, 'p90': 13.0, 'p99': 13.9, 'max': 14.0} days over 16h: 0
weekend share 0.038
hours per matter {'p10': 14.1, 'p50': 106.95, 'p90': 517.58, 'p99': 1747.8, 'max': 6596.5} top 1% share 0.121
entries per matter {'p10': 5.0, 'p50': 38.0, 'p90': 182.2, 'p99': 630.01, 'max': 2357.0} attorneys per matter {'p10': 3.0, 'p50': 6.0, 'p90': 14.0, 'p99': 33.0, 'max': 63.0}
billed/billable per matter {'p10': 0.79, 'p50': 0.9, 'p90': 0.93, 'p99': 0.96, 'max': 0.98} matters billed over 110% of work: 0 billed with no billable work: 0
invoice amount {'p10': 1406.84, 'p50': 5945.8, 'p90': 21500.21, 'p99': 58873.7, 'max': 185271.95}
matters opened by year {'2022': 1999, '2023': 2084, '2024': 2083, '2025': 1968, '2026': 1866}
TimeEntry by month {'2025-12': 31248, '2026-01': 29706, '2026-02': 26933, '2026-03': 29446, '2026-04': 29663, '2026-05': 27989, '2026-06': 28801, '2026-07': 30729, '2026-08': 28484, '2026-09': 29431, '2026-10': 29560, '2026-11': 28010}
Invoice by month {'2025-12': 2158, '2026-01': 4383, '2026-02': 3997, '2026-03': 4540, '2026-04': 4369, '2026-05': 4353, '2026-06': 4277, '2026-07': 4363, '2026-08': 4422, '2026-09': 4384, '2026-10': 4364, '2026-11': 4390}
```
