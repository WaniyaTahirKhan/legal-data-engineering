"""Fixed settings for the generator. Dates are constants so output is reproducible."""
from datetime import date

AS_OF = date(2026, 11, 30)          # the SQL Server snapshot date
WORK_START = date(2025, 12, 1)      # time, invoices and activity cover 12 months
FIRST_MATTER = date(2022, 1, 1)
INBOUND_START = date(2026, 12, 1)   # inbound files cover the following two weeks
INBOUND_END = date(2026, 12, 15)

VOLUMES = {"Client": 5000, "Attorney": 500, "Matter": 10000,
           "TimeEntry": 350000, "Invoice": 50000, "MatterActivity": 25000}
MINIMUMS = {"Client": 50, "Attorney": 40, "Matter": 100,
            "TimeEntry": 500, "Invoice": 250, "MatterActivity": 150}

# Workload limits, counting billable and non-billable hours together.
MAX_DAY_HOURS = 14
ANNUAL_CAPACITY_MEAN, ANNUAL_CAPACITY_SD = 2100, 220
ANNUAL_CAPACITY_RANGE = (1500, 2600)
WEEKEND_ACCEPTANCE = 0.1            # chance a drawn weekend date is kept
REALIZATION = (0.86, 0.98)          # invoiced amount as a share of billable value

PRACTICE_AREAS = {
    "Corporate": "Transactions", "Mergers and Acquisitions": "Transactions",
    "Real Estate": "Transactions", "Finance": "Transactions",
    "Litigation": "Disputes", "Labor and Employment": "Disputes",
    "Intellectual Property": "Advisory", "Tax": "Advisory",
}
INDUSTRIES = ["Technology", "Healthcare", "Financial Services", "Manufacturing",
              "Energy", "Retail", "Education", "Real Estate"]
OFFICES = ["Boston", "Chicago", "New York", "Philadelphia", "Washington"]
MATTER_TYPES = ["Advisory", "Transaction", "Dispute", "Regulatory", "Compliance"]
ACTIVITY_TYPES = ["Meeting", "Filing", "Research", "Correspondence", "Hearing", "Review"]

STATUSES = {
    "client_status": ["Active", "Inactive"],
    "employment_status": ["Active", "On Leave", "Departed"],
    "matter_status": ["Open", "On Hold", "Closed"],
    "billable_status": ["Billable", "Non-billable"],
    "payment_status": ["Paid", "Pending", "Overdue"],
}
