## Student Name: Wenhao Zhu
## Student ID: 219171156

from dataclasses import dataclass
from datetime import date, datetime, timedelta, time
from typing import List, Optional


# ---------------- Data Models ----------------

@dataclass(frozen=True)
class TimeWindow:
    start: time
    end: time


@dataclass(frozen=True)
class BusyInterval:
    start: time
    end: time


@dataclass(frozen=True)
class Slot:
    start_time: time


# ---------------- Core Function ----------------

def suggest_slots(
    day: date,
    working_hours: TimeWindow,
    busy_intervals: List[BusyInterval],
    duration: timedelta,
    n: int,
    buffer: timedelta = timedelta(0),
    candidate_window: Optional[TimeWindow] = None
) -> List[Slot]:

    if n <= 0 or duration <= timedelta(0):
        return []

    def to_dt(t: time) -> datetime:
        return datetime.combine(day, t)

    # ---------- Step 1: Effective working window ----------
    start = to_dt(working_hours.start)
    end = to_dt(working_hours.end)

    if candidate_window:
        c_start = to_dt(candidate_window.start)
        c_end = to_dt(candidate_window.end)

        start = max(start, c_start)
        end = min(end, c_end)

        if start >= end:
            return []

    # ---------- Step 2: Normalize busy intervals ----------
    intervals = []

    for b in busy_intervals:
        if b.start >= b.end:
            continue

        s = to_dt(b.start) - buffer
        e = to_dt(b.end) + buffer

        s = max(s, start)
        e = min(e, end)

        if s < e:
            intervals.append((s, e))

    # ---------- Step 3: Merge intervals ----------
    intervals.sort()
    merged = []

    for s, e in intervals:
        if not merged:
            merged.append([s, e])
        else:
            ps, pe = merged[-1]
            if s <= pe:  # overlap or adjacent
                merged[-1][1] = max(pe, e)
            else:
                merged.append([s, e])

    # ---------- Step 4: Build free gaps ----------
    free = []
    prev = start

    for s, e in merged:
        if prev < s:
            free.append((prev, s))
        prev = max(prev, e)

    if prev < end:
        free.append((prev, end))

    # ---------- Step 5: Generate slots ----------
    result: List[Slot] = []

    for gs, ge in free:
        cur = gs

        while cur + duration <= ge:
            result.append(Slot(start_time=cur.time()))

            if len(result) == n:
                return result

            cur += timedelta(minutes=1)

    return result