"""Build the valid records that will be loaded into SQL Server."""
import random
from bisect import bisect_right
from datetime import date, datetime, time, timedelta

from faker import Faker

from python.generators import billing
from python.generators import config as cfg


def day_between(rng, start, end):
    return start + timedelta(days=rng.randint(0, (end - start).days))


def stamp(rng, day):
    """updated_at: a business-hours time on the given day, never after AS_OF."""
    moment = datetime.combine(min(day, cfg.AS_OF), time(8))
    return (moment + timedelta(seconds=rng.randint(0, 36000))).isoformat(sep=" ")


def tracked(rng, row, day):
    row["updated_at"] = stamp(rng, day)
    row["is_deleted"] = 0
    return row


def money(value):
    return f"{value:.2f}"


def generate(seed, volumes):
    rng = random.Random(seed)
    fake = Faker("en_US")
    fake.seed_instance(seed)
    areas = list(cfg.PRACTICE_AREAS)

    practice_areas = [
        tracked(rng, {"practice_area": a, "practice_group": g}, cfg.FIRST_MATTER)
        for a, g in cfg.PRACTICE_AREAS.items()]

    clients = []
    for i in range(1, volumes["Client"] + 1):
        since = day_between(rng, date(2005, 1, 1), cfg.AS_OF - timedelta(days=30))
        clients.append(tracked(rng, {
            "client_id": i, "client_name": fake.company(),
            "industry": rng.choice(cfg.INDUSTRIES),
            "location": f"{fake.city()}, {fake.state_abbr()}",
            "client_since": since,
            "client_status": rng.choices(["Active", "Inactive"], [85, 15])[0],
        }, since))

    attorneys, left_on = [], {}
    for i in range(1, volumes["Attorney"] + 1):
        # The first attorney of each practice area is a long-serving, active one,
        # so every matter has an eligible lead.
        anchor = i <= len(areas)
        hired = day_between(rng, date(2005, 1, 1),
                            date(2015, 1, 1) if anchor else date(2025, 6, 30))
        status = "Active" if anchor else rng.choices(
            cfg.STATUSES["employment_status"], [90, 4, 6])[0]
        if status == "Departed":
            left_on[i] = day_between(rng, max(hired, cfg.WORK_START), cfg.AS_OF)
        seniority = (cfg.AS_OF - hired).days / 365
        attorneys.append(tracked(rng, {
            "attorney_id": i, "attorney_name": fake.name(),
            "practice_area": areas[(i - 1) % len(areas)],
            "office_location": rng.choice(cfg.OFFICES),
            "hourly_rate": money(5 * round((350 + 28 * seniority
                                            + rng.gauss(0, 40)) / 5)),
            "hire_date": hired, "employment_status": status,
        }, left_on.get(i, hired)))

    by_area = {a: [x for x in attorneys if x["practice_area"] == a] for a in areas}

    def available(a, start, end):
        return a["hire_date"] <= start and left_on.get(a["attorney_id"], date.max) >= end

    matters, teams, size = [], {}, {}
    by_age = sorted(clients, key=lambda c: (c["client_since"], c["client_id"]))
    joined = [c["client_since"] for c in by_age]
    for i in range(1, volumes["Matter"] + 1):
        # Draw the date first, then a client who existed by then. Drawing the client
        # first would crowd openings toward the end of the range.
        opened = day_between(rng, cfg.FIRST_MATTER, cfg.AS_OF)
        client = by_age[rng.randrange(bisect_right(joined, opened))]
        closed = opened + timedelta(days=1 + int(rng.expovariate(1 / 500)))
        if closed <= cfg.AS_OF:
            status = "Closed"
        else:
            closed, status = None, rng.choices(["Open", "On Hold"], [92, 8])[0]
        area = rng.choice(areas)
        end = closed or cfg.AS_OF
        leads = [a for a in by_area[area] if available(a, opened, end)]
        lead = rng.choice(leads)
        size[i] = rng.lognormvariate(0, 1)
        extra = rng.randint(1, 4) + int(3 * size[i])
        others = rng.sample(by_area[area], min(extra, len(by_area[area])))
        teams[i] = [lead] + [a for a in others if a is not lead]
        matters.append(tracked(rng, {
            "matter_id": i, "client_id": client["client_id"],
            "lead_attorney_id": lead["attorney_id"], "practice_area": area,
            "matter_type": rng.choice(cfg.MATTER_TYPES), "matter_status": status,
            "open_date": opened, "close_date": closed,
        }, closed or opened))

    # Matters open at some point in the work window, with uneven workload.
    workable = [m for m in matters if (m["close_date"] or cfg.AS_OF) >= cfg.WORK_START]
    # Weight by days open in the window, so briefly open matters do not cause spikes.
    weights = [size[m["matter_id"]]
               * (1 + (min(m["close_date"] or cfg.AS_OF, cfg.AS_OF)
                       - max(m["open_date"], cfg.WORK_START)).days)
               for m in workable]

    def work_day(matter):
        first = max(matter["open_date"], cfg.WORK_START)
        last = matter["close_date"] or cfg.AS_OF
        while True:
            day = day_between(rng, first, last)
            if day.weekday() < 5 or rng.random() < cfg.WEEKEND_ACCEPTANCE:
                return day
            if (last - first).days < 2:  # matter only open on a weekend
                return day

    window = (cfg.AS_OF - cfg.WORK_START).days + 1
    capacity = {}
    for a in attorneys:
        low, high = cfg.ANNUAL_CAPACITY_RANGE
        hours = min(high, max(low, rng.gauss(cfg.ANNUAL_CAPACITY_MEAN,
                                             cfg.ANNUAL_CAPACITY_SD)))
        end = left_on.get(a["attorney_id"], cfg.AS_OF)
        employed = (end - max(a["hire_date"], cfg.WORK_START)).days + 1
        capacity[a["attorney_id"]] = hours * max(0, employed) / window
    year_load = dict.fromkeys(capacity, 0.0)
    day_load = {}

    def room(a, day, hours):
        key = a["attorney_id"]
        return (available(a, day, day)
                and year_load[key] + hours <= capacity[key]
                and day_load.get((key, day), 0) + hours <= cfg.MAX_DAY_HOURS)

    def time_items(count):
        """Yield (matter, attorney, day, hours) within every workload limit."""
        made, misses = 0, 0
        while made < count:
            for matter in rng.choices(workable, weights, k=count - made):
                day = work_day(matter)
                hours = min(12, max(0.1, round(rng.lognormvariate(0.8, 0.7), 1)))
                team = [a for a in teams[matter["matter_id"]] if room(a, day, hours)]
                if not team:  # a colleague from the practice area covers
                    pool = by_area[matter["practice_area"]]
                    team = [a for a in rng.sample(pool, min(15, len(pool)))
                            if room(a, day, hours)]
                if not team:
                    misses += 1
                    if misses > count:
                        raise RuntimeError("Too many time entries for attorney capacity")
                    continue
                left = [capacity[a["attorney_id"]] - year_load[a["attorney_id"]]
                        for a in team]
                attorney = rng.choices(team, left)[0]
                year_load[attorney["attorney_id"]] += hours
                key = (attorney["attorney_id"], day)
                day_load[key] = day_load.get(key, 0) + hours
                made += 1
                yield matter, attorney, day, hours

    def work_items(count):
        """Yield (matter, attorney, day) with the attorney employed on that day."""
        made = 0
        while made < count:
            for matter in rng.choices(workable, weights, k=count - made):
                day = day_between(rng, max(matter["open_date"], cfg.WORK_START),
                                  matter["close_date"] or cfg.AS_OF)
                team = [a for a in teams[matter["matter_id"]] if available(a, day, day)]
                if team:
                    made += 1
                    yield matter, rng.choice(team), day

    time_entries = []
    for i, (matter, attorney, day, hours) in enumerate(time_items(volumes["TimeEntry"]), 1):
        rate = float(attorney["hourly_rate"]) / 1.04 ** (cfg.AS_OF.year - day.year)
        time_entries.append(tracked(rng, {
            "time_entry_id": i, "matter_id": matter["matter_id"],
            "attorney_id": attorney["attorney_id"], "entry_date": day,
            "hours_worked": money(hours),
            "billing_rate": money(5 * round(rate / 5)),
            "billable_status": rng.choices(cfg.STATUSES["billable_status"], [82, 18])[0],
        }, day))

    client_of = {m["matter_id"]: m["client_id"] for m in matters}
    invoices = []
    for i, (issued, matter_id, value) in enumerate(
            billing.bills(rng, time_entries, volumes["Invoice"]), 1):
        paid = issued + timedelta(days=int(rng.gammavariate(3, 14)))
        if paid > cfg.AS_OF or rng.random() < 0.05:
            status = "Overdue" if (cfg.AS_OF - issued).days > 45 else "Pending"
            paid = None
        else:
            status = "Paid"
        invoices.append(tracked(rng, {
            "invoice_id": i, "matter_id": matter_id,
            "client_id": client_of[matter_id], "invoice_date": issued,
            "invoice_amount": money(value * rng.uniform(*cfg.REALIZATION)),
            "payment_status": status, "payment_date": paid,
        }, paid or issued))

    activity = []
    for i, (matter, attorney, day) in enumerate(work_items(volumes["MatterActivity"]), 1):
        kind = rng.choice(cfg.ACTIVITY_TYPES)
        moment = datetime.combine(day, time(rng.randint(8, 18), rng.randint(0, 59)))
        activity.append(tracked(rng, {
            "activity_id": i, "matter_id": matter["matter_id"],
            "attorney_id": attorney["attorney_id"], "activity_type": kind,
            "activity_date": moment.isoformat(sep=" "),
            "activity_description": f"Synthetic {kind.lower()} note for matter {matter['matter_id']}",
        }, day))

    return {"PracticeArea": practice_areas, "Client": clients, "Attorney": attorneys,
            "Matter": matters, "TimeEntry": time_entries, "Invoice": invoices,
            "MatterActivity": activity}
