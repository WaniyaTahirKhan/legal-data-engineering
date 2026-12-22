"""Classify inbound CSV rows against data quality rules DQ1 to DQ8.

Reads only the CSV files, never the manifest, so the two can be compared.
Run: python -m python.validation.rules data/raw
"""
import csv
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from python.generators import config as cfg

ORDER = ["Client", "Attorney", "Matter", "TimeEntry", "Invoice", "MatterActivity"]
KEY = {"Client": "client_id", "Attorney": "attorney_id", "Matter": "matter_id",
       "TimeEntry": "time_entry_id", "Invoice": "invoice_id",
       "MatterActivity": "activity_id"}
OPTIONAL = {"close_date", "payment_date", "industry", "location"}
DATES = {"client_since", "hire_date", "open_date", "close_date", "entry_date",
         "invoice_date", "payment_date", "activity_date"}
PARENTS = {"client_id": "Client", "attorney_id": "Attorney",
           "lead_attorney_id": "Attorney", "matter_id": "Matter",
           "practice_area": "PracticeArea"}
ALLOWED = dict(cfg.STATUSES, activity_type=cfg.ACTIVITY_TYPES)
POSITIVE = {"hourly_rate", "hours_worked", "billing_rate", "invoice_amount"}


def read(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def check_row(entity, row, parents):
    """Return (rule_id or None, cleaned row)."""
    clean = {k: v.strip() for k, v in row.items()}
    repaired = clean != row
    if any(v == "" for k, v in clean.items() if k not in OPTIONAL):
        return "DQ2", clean
    for column, choices in ALLOWED.items():
        if column in clean:
            match = {c.lower(): c for c in choices}.get(clean[column].lower())
            if match is None:
                return "DQ8", clean
            repaired |= match != clean[column]
            clean[column] = match
    latest = datetime.fromisoformat(clean["updated_at"]).date()
    for column in DATES & clean.keys():
        if clean[column]:
            try:
                value = datetime.fromisoformat(clean[column]).date()
            except ValueError:
                return "DQ5", clean
            if value > latest:
                return "DQ5", clean
    if clean.get("close_date") and date.fromisoformat(clean["close_date"]) < date.fromisoformat(clean["open_date"]):
        return "DQ5", clean
    for column in POSITIVE & clean.keys():
        try:
            number = float(clean[column])
        except ValueError:
            return "DQ8", clean
        if not 0 < number or (column == "hours_worked" and number > 24):
            return "DQ8", clean
    for column, parent in PARENTS.items():
        if column in clean and parent != entity and clean[column] not in parents[parent]:
            return "DQ6", clean
    if entity == "Invoice" and parents["Matter"][clean["matter_id"]] != clean["client_id"]:
        return "DQ7", clean
    if any(column in clean and clean[column] == "" for column in ("industry", "location")):
        return "DQ3", clean
    return ("DQ4" if repaired else None), clean


def classify(root):
    """Return (source, issues, accepted). accepted = {entity: [cleaned rows]}."""
    root = Path(root)
    source = {e: read(root / "source" / f"{e}.csv") for e in ["PracticeArea", *ORDER]}
    parents = {"PracticeArea": {r["practice_area"]: None for r in source["PracticeArea"]}}
    issues, accepted = [], {}
    for entity in ORDER:
        key = KEY[entity]
        # Matter maps to its client_id for DQ7; other parents only need the key.
        parents[entity] = {r[key]: r.get("client_id") for r in source[entity]}
        rows = read(root / "inbound" / f"{entity}.csv")
        # Among inbound rows sharing a key, the latest updated_at is the candidate.
        newest = {}
        for number, row in enumerate(rows, 1):
            if row[key] not in newest or row["updated_at"] > newest[row[key]][0]:
                newest[row[key]] = (row["updated_at"], number)
        new_parents = {}
        accepted[entity] = []
        for number, row in enumerate(rows, 1):
            if row[key] in parents[entity] or newest[row[key]][1] != number:
                issues.append((entity, number, "DQ1"))
                continue
            rule, clean = check_row(entity, row, parents)
            if rule:
                issues.append((entity, number, rule))
            if rule in (None, "DQ3", "DQ4"):
                accepted[entity].append(clean)
                new_parents[clean[key]] = clean.get("client_id")
        parents[entity].update(new_parents)
    return source, issues, accepted


def validate(root):
    """Return (issues, accepted_counts). issues = [(entity, row_number, rule_id)]."""
    _, issues, accepted = classify(root)
    return issues, {entity: len(rows) for entity, rows in accepted.items()}


if __name__ == "__main__":
    found, loaded = validate(sys.argv[1] if len(sys.argv) > 1 else "data/raw")
    print("accepted new rows:", loaded)
    print("issues by rule:", dict(sorted(Counter(i[2] for i in found).items())))
