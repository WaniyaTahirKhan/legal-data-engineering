"""Business metrics computed from the source CSV files.

Utilization = billable hours / (ANNUAL_TARGET x available FTE years)

* Attorneys counted: employment_status Active or On Leave. Departed attorneys are
  left out of both sides because the source records no departure date.
* FTE years per attorney: share of the period on or after hire_date.
* On Leave attorneys count as fully available (no leave dates are recorded).
"""
from datetime import date

from python.generators import config as cfg
from python.validation.rules import read

ANNUAL_TARGET = 1800


def utilization(root, start=cfg.WORK_START, end=cfg.AS_OF):
    """Return (ratio, billable_hours, fte_years). root holds source/."""
    fte = {}
    for a in read(root / "source" / "Attorney.csv"):
        if a["employment_status"] != "Departed":
            first = max(date.fromisoformat(a["hire_date"]), start)
            fte[a["attorney_id"]] = max(0, (end - first).days + 1) / 365
    hours = sum(
        float(t["hours_worked"]) for t in read(root / "source" / "TimeEntry.csv")
        if t["billable_status"] == "Billable" and t["attorney_id"] in fte
        and start.isoformat() <= t["entry_date"] <= end.isoformat())
    years = sum(fte.values())
    return hours / (ANNUAL_TARGET * years), hours, years
