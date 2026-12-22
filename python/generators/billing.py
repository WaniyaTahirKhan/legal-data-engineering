"""Turn billable time into invoices, so every invoice traces to real work.

Billable value is grouped by matter and half-month. Bills are issued 1 to 15 days
after the period ends; work whose bill would fall after AS_OF stays unbilled.
Small neighbouring periods of one matter are then combined, or large ones split,
to reach the requested invoice count.
"""
import heapq
from calendar import monthrange
from datetime import date, timedelta

from python.generators import config as cfg


def period_end(day):
    last = 15 if day.day <= 15 else monthrange(day.year, day.month)[1]
    return date(day.year, day.month, last)


def bills(rng, time_entries, count):
    """Return `count` tuples (issued_date, matter_id, billable_value)."""
    work = {}
    for t in time_entries:
        if t["billable_status"] == "Billable":
            key = (t["matter_id"], period_end(t["entry_date"]))
            work[key] = work.get(key, 0) + float(t["hours_worked"]) * float(t["billing_rate"])

    groups = []  # [value, issued, matter_id, previous, next, alive]
    last_of = {}
    for (matter_id, end), value in sorted(work.items()):
        issued = end + timedelta(days=rng.randint(1, 15))
        if issued > cfg.AS_OF:
            continue
        index = len(groups)
        before = last_of.get(matter_id)
        groups.append([value, issued, matter_id, before, None, True])
        if before is not None:
            groups[before][4] = index
        last_of[matter_id] = index

    alive = len(groups)
    smallest = [(g[0], i) for i, g in enumerate(groups)]
    heapq.heapify(smallest)
    while alive > count:
        if not smallest:
            raise RuntimeError("Fewer invoices requested than matters with billable work")
        value, i = heapq.heappop(smallest)
        group = groups[i]
        if not group[5] or group[0] != value:
            continue
        j = group[4] if group[4] is not None else group[3]
        if j is None:
            continue  # the matter's only bill
        other = groups[j]
        other[0] += value
        other[1] = max(other[1], group[1])
        previous, following = group[3], group[4]
        if previous is not None:
            groups[previous][4] = following
        if following is not None:
            groups[following][3] = previous
        group[5] = False
        alive -= 1
        heapq.heappush(smallest, (other[0], j))

    result = [(g[1], g[2], g[0]) for g in groups if g[5]]
    if len(result) < count:
        largest = [(-value, n, issued, matter) for n, (issued, matter, value) in enumerate(result)]
        heapq.heapify(largest)
        serial = len(largest)
        while len(largest) < count:
            negative, _, issued, matter = heapq.heappop(largest)
            for share in (0.6, 0.4):
                heapq.heappush(largest, (negative * share, serial, issued, matter))
                serial += 1
        result = [(issued, matter, -negative) for negative, _, issued, matter in largest]
    return sorted(result, key=lambda b: (b[0], b[1]))
