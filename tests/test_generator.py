import hashlib
import os
from collections import Counter

import pytest

from python.generators import config as cfg
from python.generators.run import build
from python.validation.metrics import utilization
from python.validation.rules import KEY, read, validate

SCALE = float(os.getenv("TEST_SCALE", "0.02"))


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    path = tmp_path_factory.mktemp("data")
    build(path, seed=42, scale=SCALE)
    return path


def table(out, name):
    return read(out / "source" / f"{name}.csv")


def digest(path):
    files = sorted(path.rglob("*.*"))
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()


def test_same_seed_same_bytes_and_new_seed_differs(out, tmp_path):
    build(tmp_path / "again", seed=42, scale=SCALE)
    build(tmp_path / "other", seed=7, scale=SCALE)
    assert digest(out) == digest(tmp_path / "again") != digest(tmp_path / "other")


def test_keys_unique_and_references_valid(out):
    ids = {e: [r[k] for r in table(out, e)] for e, k in KEY.items()}
    for entity, values in ids.items():
        assert len(values) == len(set(values)), entity
    clients, matters, attorneys = map(set, (ids["Client"], ids["Matter"], ids["Attorney"]))
    assert {m["client_id"] for m in table(out, "Matter")} <= clients
    assert {m["lead_attorney_id"] for m in table(out, "Matter")} <= attorneys
    for name in ("TimeEntry", "MatterActivity"):
        assert {r["matter_id"] for r in table(out, name)} <= matters
        assert {r["attorney_id"] for r in table(out, name)} <= attorneys


def test_business_rules_hold_in_source_data(out):
    matters = {m["matter_id"]: m for m in table(out, "Matter")}
    hired = {a["attorney_id"]: a["hire_date"] for a in table(out, "Attorney")}
    for m in matters.values():
        assert (m["matter_status"] == "Closed") == bool(m["close_date"])
        assert not m["close_date"] or m["close_date"] >= m["open_date"]
        assert hired[m["lead_attorney_id"]] <= m["open_date"]
    for t in table(out, "TimeEntry"):
        m = matters[t["matter_id"]]
        assert m["open_date"] <= t["entry_date"] <= (m["close_date"] or "9999")
        assert hired[t["attorney_id"]] <= t["entry_date"]
    for i in table(out, "Invoice"):
        assert i["client_id"] == matters[i["matter_id"]]["client_id"]
        assert (i["payment_status"] == "Paid") == bool(i["payment_date"])
        assert not i["payment_date"] or i["payment_date"] >= i["invoice_date"]


def test_invoices_do_not_pile_up_on_snapshot_date(out):
    dates = Counter(i["invoice_date"] for i in table(out, "Invoice"))
    assert dates["2026-11-30"] < 0.02 * sum(dates.values())


def test_work_is_spread_across_the_year(out):
    months = Counter(t["entry_date"][:7] for t in table(out, "TimeEntry"))
    mean = sum(months.values()) / 12
    assert len(months) == 12
    assert all(0.7 * mean < n < 1.3 * mean for n in months.values()), months


def test_workload_is_physically_possible(out):
    day, year = Counter(), Counter()
    for t in table(out, "TimeEntry"):
        day[t["attorney_id"], t["entry_date"]] += float(t["hours_worked"])
        year[t["attorney_id"]] += float(t["hours_worked"])
    assert max(day.values()) <= cfg.MAX_DAY_HOURS + 1e-6
    assert max(year.values()) <= cfg.ANNUAL_CAPACITY_RANGE[1]


def accepted_inbound(out, entity):
    rejected = {int(m["row_number"]) for m in read(out / "manifest.csv")
                if m["entity"] == entity and m["expected_action"] == "reject"}
    return [r for n, r in enumerate(read(out / "inbound" / f"{entity}.csv"), 1)
            if n not in rejected]


def test_new_inbound_rows_respect_the_same_limits(out):
    day, value, billed = Counter(), Counter(), Counter()
    for t in table(out, "TimeEntry") + accepted_inbound(out, "TimeEntry"):
        day[t["attorney_id"], t["entry_date"]] += float(t["hours_worked"])
        if t["billable_status"].strip().lower() == "billable":
            value[t["matter_id"]] += float(t["hours_worked"]) * float(t["billing_rate"])
    assert max(day.values()) <= cfg.MAX_DAY_HOURS + 1e-6
    for i in table(out, "Invoice") + accepted_inbound(out, "Invoice"):
        billed[i["matter_id"]] += float(i["invoice_amount"])
    assert all(a <= value[m] * cfg.REALIZATION[1] + 1 for m, a in billed.items())


def test_each_matter_is_billed_within_its_recorded_work(out):
    value, first, billed = Counter(), {}, Counter()
    for t in table(out, "TimeEntry"):
        if t["billable_status"] == "Billable":
            m = t["matter_id"]
            value[m] += float(t["hours_worked"]) * float(t["billing_rate"])
            first[m] = min(first.get(m, "9999"), t["entry_date"])
    for i in table(out, "Invoice"):
        billed[i["matter_id"]] += float(i["invoice_amount"])
        assert i["invoice_date"] > first[i["matter_id"]]
    for matter, amount in billed.items():
        assert amount <= value[matter] * cfg.REALIZATION[1] + 1, matter


def test_invoice_count_is_exact(out):
    assert len(table(out, "Invoice")) == round(cfg.VOLUMES["Invoice"] * SCALE)


def test_utilization_uses_documented_formula(tmp_path):
    (tmp_path / "source").mkdir()
    (tmp_path / "source/Attorney.csv").write_text(
        "attorney_id,hire_date,employment_status\n"
        "1,2020-01-01,Active\n2,2026-06-01,Active\n3,2020-01-01,Departed\n")
    (tmp_path / "source/TimeEntry.csv").write_text(
        "attorney_id,entry_date,hours_worked,billable_status\n"
        "1,2026-01-05,900,Billable\n1,2026-01-06,50,Non-billable\n"
        "3,2026-01-05,500,Billable\n")
    ratio, hours, years = utilization(tmp_path)
    assert hours == 900
    assert years == pytest.approx((365 + 183) / 365)
    assert ratio == pytest.approx(900 / (1800 * years))


def test_validator_finds_exactly_the_manifest(out):
    expected = sorted((m["entity"], int(m["row_number"]), m["rule_id"])
                      for m in read(out / "manifest.csv"))
    issues, _ = validate(out)
    assert sorted(issues) == expected


def test_accepted_rows_reconcile_with_manifest(out):
    _, accepted = validate(out)
    rejected = Counter(m["entity"] for m in read(out / "manifest.csv")
                       if m["expected_action"] == "reject")
    for entity, count in accepted.items():
        assert count == len(read(out / "inbound" / f"{entity}.csv")) - rejected[entity]
