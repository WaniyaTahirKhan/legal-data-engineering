"""Build inbound CSV rows: valid new records plus deliberately corrupted ones.

Each corrupted row has exactly one problem and one manifest entry.
Run order matters: parents first, so children can reference accepted new parents.
"""
import random
from datetime import datetime, time, timedelta

from python.generators import config as cfg
from python.generators.clean import day_between

KEYS = {"Client": "client_id", "Attorney": "attorney_id", "Matter": "matter_id",
        "TimeEntry": "time_entry_id", "Invoice": "invoice_id",
        "MatterActivity": "activity_id"}
EXPECTED = {"DQ1": "reject", "DQ2": "reject", "DQ3": "flag", "DQ4": "repair",
            "DQ5": "reject", "DQ6": "reject", "DQ7": "reject", "DQ8": "reject"}

# entity -> list of (rule, column, bad value). None means computed below.
ISSUES = {
    "Client": [("DQ1", "client_id", None), ("DQ2", "client_name", ""),
               ("DQ3", "industry", ""), ("DQ3", "location", ""),
               ("DQ4", "client_status", "  ACTIVE "), ("DQ5", "client_since", "2026-02-30"),
               ("DQ8", "client_status", "Unknown")],
    "Attorney": [("DQ1", "attorney_id", None), ("DQ2", "attorney_name", ""),
                 ("DQ4", "employment_status", " active"), ("DQ5", "hire_date", "13/45/2026"),
                 ("DQ6", "practice_area", "Maritime"), ("DQ8", "hourly_rate", "-50.00")],
    "Matter": [("DQ1", "matter_id", None), ("DQ2", "client_id", ""),
               ("DQ4", "matter_status", "OPEN  "), ("DQ5", "open_date", "2099-01-01"),
               ("DQ6", "client_id", "999999999"), ("DQ8", "matter_status", "Lost")],
    "TimeEntry": [("DQ1", "time_entry_id", None), ("DQ2", "entry_date", ""),
                  ("DQ4", "billable_status", "BILLABLE "), ("DQ5", "entry_date", "2026-13-01"),
                  ("DQ6", "matter_id", "999999999"), ("DQ6", "attorney_id", "999999999"),
                  ("DQ8", "hours_worked", "30.00")],
    "Invoice": [("DQ1", "invoice_id", None), ("DQ2", "invoice_amount", ""),
                ("DQ4", "payment_status", " pending"), ("DQ5", "invoice_date", "not a date"),
                ("DQ6", "matter_id", "999999999"), ("DQ7", "client_id", None),
                ("DQ8", "invoice_amount", "-500.00")],
    "MatterActivity": [("DQ1", "activity_id", None), ("DQ2", "activity_date", ""),
                       ("DQ4", "activity_type", "  MEETING"),
                       ("DQ5", "activity_date", "2026-02-30 10:00:00"),
                       ("DQ6", "matter_id", "999999999"), ("DQ8", "activity_type", "Nap")],
}


def generate(seed, data):
    rng = random.Random(seed + 1)
    leads = {}
    for a in data["Attorney"]:
        if a["employment_status"] == "Active":
            leads.setdefault(a["practice_area"], a)
    open_matters = [m for m in data["Matter"] if m["matter_status"] == "Open"]
    clients = data["Client"]
    next_id = {e: len(data[e]) + 1 for e in KEYS}
    rate_of = {a["attorney_id"]: a["hourly_rate"] for a in data["Attorney"]}
    day_load = {}

    # Billable value not yet invoiced, per open matter, so new bills trace to work.
    headroom = {m["matter_id"]: 0.0 for m in open_matters}
    for t in data["TimeEntry"]:
        if t["matter_id"] in headroom and t["billable_status"] == "Billable":
            headroom[t["matter_id"]] += (float(t["hours_worked"])
                                         * float(t["billing_rate"]) * cfg.REALIZATION[1])
    for i in data["Invoice"]:
        if i["matter_id"] in headroom:
            headroom[i["matter_id"]] -= float(i["invoice_amount"])
    billable_matters = [m for m in open_matters if headroom[m["matter_id"]] > 100]

    def stamp():
        day = day_between(rng, cfg.INBOUND_START, cfg.INBOUND_END)
        moment = datetime.combine(day, time(8)) + timedelta(seconds=rng.randint(0, 36000))
        return day, moment.isoformat(sep=" ")

    def new_row(entity):
        day, updated = stamp()
        key = next_id[entity]
        next_id[entity] += 1
        template = dict(rng.choice(data[entity]))
        template.update({KEYS[entity]: key, "updated_at": updated, "is_deleted": 0})
        if entity == "Client":
            template.update(client_name=f"Inbound Client {key} LLC", client_since=day)
        elif entity == "Attorney":
            template.update(attorney_name=f"Inbound Attorney {key}", hire_date=day,
                            employment_status="Active")
        elif entity == "Matter":
            area = rng.choice(list(cfg.PRACTICE_AREAS))
            template.update(client_id=rng.choice(clients)["client_id"], practice_area=area,
                            lead_attorney_id=leads[area]["attorney_id"],
                            matter_status="Open", open_date=day, close_date=None)
        else:
            matter = rng.choice(billable_matters if entity == "Invoice" else open_matters)
            if entity == "TimeEntry":  # respect the daily limit
                hours = float(template["hours_worked"])
                while day_load.get((matter["lead_attorney_id"], day), 0) + hours > cfg.MAX_DAY_HOURS:
                    matter = rng.choice(open_matters)
                slot = (matter["lead_attorney_id"], day)
                day_load[slot] = day_load.get(slot, 0) + hours
                template["billing_rate"] = rate_of[matter["lead_attorney_id"]]
            template["matter_id"] = matter["matter_id"]
            if entity == "Invoice":
                amount = headroom[matter["matter_id"]] * rng.uniform(0.3, 0.6)
                headroom[matter["matter_id"]] -= amount
                template.update(client_id=matter["client_id"], invoice_date=day,
                                invoice_amount=f"{amount:.2f}",
                                payment_status="Pending", payment_date=None)
            else:
                template["attorney_id"] = matter["lead_attorney_id"]
                if entity == "TimeEntry":
                    template["entry_date"] = day
                else:
                    template["activity_date"] = f"{day} 10:00:00"
        return template

    files, manifest = {}, []
    for entity, issues in ISSUES.items():
        total = len(data[entity])
        rows = [(new_row(entity), None) for _ in range(max(5, total // 100))]
        for n in range(max(2 * len(issues), total // 50)):
            rule, column, bad = issues[n % len(issues)]
            if rule == "DQ1":  # same key as a SQL Server record, newer timestamp
                row = dict(rng.choice(data[entity]))
                row["updated_at"] = stamp()[1]
                bad = row[column]
            else:
                row = new_row(entity)
                if rule == "DQ7":
                    bad = rng.choice([c["client_id"] for c in clients
                                      if c["client_id"] != row["client_id"]])
                row[column] = bad
            rows.append((row, (rule, column, bad)))
        rng.shuffle(rows)
        files[entity] = [row for row, _ in rows]
        for number, (row, issue) in enumerate(rows, 1):
            if issue:
                rule, column, bad = issue
                manifest.append({"entity": entity, "row_number": number,
                                 "business_key": row[KEYS[entity]], "rule_id": rule,
                                 "column_name": column, "bad_value": bad,
                                 "expected_action": EXPECTED[rule]})
    return files, manifest
