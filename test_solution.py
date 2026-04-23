import pytest
from datetime import date, datetime, time, timedelta

from solution import TimeWindow, BusyInterval, Slot, suggest_slots


# ---------- Helpers ----------

def combine(d: date, t: time) -> datetime:
    return datetime.combine(d, t)


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def in_window(win: TimeWindow, t: time) -> bool:
    return win.start <= t < win.end


# ---------- Unified Validator ----------

def assert_slots_valid(slots, day, working_hours, busy_intervals, duration, n, buffer, candidate_window):
    assert isinstance(slots, list)
    assert len(slots) <= n

    # AC1 / C1: deterministic ordering
    assert slots == sorted(slots, key=lambda s: s.start_time)

    wh_end = combine(day, working_hours.end)

    for s in slots:
        start_dt = combine(day, s.start_time)
        end_dt = start_dt + duration

        # must be within working hours
        assert in_window(working_hours, s.start_time)
        assert end_dt <= wh_end

        if candidate_window:
            assert in_window(candidate_window, s.start_time)
            assert end_dt <= combine(day, candidate_window.end)

        # no overlap with buffered busy intervals
        for b in busy_intervals:
            b_start = combine(day, b.start) - buffer
            b_end = combine(day, b.end) + buffer
            assert not overlaps(start_dt, end_dt, b_start, b_end)


# ==================================================
# TEST 1: Basic availability
# Covers: C1, C3, AC1
# ==================================================
def test_basic_slots_generated():
    day = date(2026, 4, 23)
    working = TimeWindow(time(9, 0), time(12, 0))
    busy = []
    duration = timedelta(minutes=30)

    out = suggest_slots(day, working, busy, duration, n=5)

    assert_slots_valid(out, day, working, busy, duration, 5, timedelta(0), None)
    assert len(out) > 0


# ==================================================
# TEST 2: Determinism (same input → same output)
# Covers: C4, AC1
# ==================================================
def test_deterministic_output():
    day = date(2026, 4, 23)
    working = TimeWindow(time(9, 0), time(17, 0))

    busy = [
        BusyInterval(time(10, 0), time(10, 30)),
        BusyInterval(time(13, 0), time(14, 0)),
    ]

    duration = timedelta(minutes=30)

    out1 = suggest_slots(day, working, busy, duration, n=10)
    out2 = suggest_slots(day, working, busy, duration, n=10)

    assert [s.start_time for s in out1] == [s.start_time for s in out2]


# ==================================================
# TEST 3: Overlapping + unsorted intervals
# Covers: C2, EC2
# ==================================================
def test_overlapping_busy_intervals():
    day = date(2026, 4, 23)
    working = TimeWindow(time(9, 0), time(12, 0))

    busy = [
        BusyInterval(time(10, 30), time(11, 0)),
        BusyInterval(time(10, 0), time(10, 45)),
        BusyInterval(time(9, 30), time(9, 45)),
    ]

    duration = timedelta(minutes=15)

    out = suggest_slots(day, working, busy, duration, n=8)

    assert_slots_valid(out, day, working, busy, duration, 8, timedelta(0), None)


# ==================================================
# TEST 4: Candidate window restriction
# Covers: C5, AC5
# ==================================================
def test_candidate_window_restriction():
    day = date(2026, 4, 23)

    working = TimeWindow(time(9, 0), time(17, 0))
    candidate = TimeWindow(time(13, 0), time(15, 0))

    busy = []
    duration = timedelta(minutes=30)

    out = suggest_slots(
        day,
        working,
        busy,
        duration,
        n=5,
        candidate_window=candidate
    )

    assert_slots_valid(out, day, working, busy, duration, 5, timedelta(0), candidate)

    for s in out:
        assert candidate.start <= s.start_time < candidate.end


# ==================================================
# TEST 5: Buffer reduces availability
# Covers: C2, EC4
# ==================================================
def test_buffer_reduces_slots():
    day = date(2026, 4, 23)
    working = TimeWindow(time(9, 0), time(11, 0))

    busy = [
        BusyInterval(time(9, 30), time(9, 50)),
        BusyInterval(time(10, 10), time(10, 30)),
    ]

    duration = timedelta(minutes=20)

    no_buffer = suggest_slots(day, working, busy, duration, n=10)
    with_buffer = suggest_slots(
        day,
        working,
        busy,
        duration,
        n=10,
        buffer=timedelta(minutes=5)
    )

    assert_slots_valid(no_buffer, day, working, busy, duration, 10, timedelta(0), None)
    assert_slots_valid(with_buffer, day, working, busy, duration, 10, timedelta(minutes=5), None)

    assert len(with_buffer) <= len(no_buffer)


# ==================================================
# TEST 6: No availability (fully blocked)
# Covers: AC8, EC5
# ==================================================
def test_no_slots_due_to_full_block():
    day = date(2026, 4, 23)
    working = TimeWindow(time(9, 0), time(10, 0))

    busy = [BusyInterval(time(9, 0), time(10, 0))]
    duration = timedelta(minutes=15)

    out = suggest_slots(day, working, busy, duration, n=5)

    assert out == []


# ==================================================
# TEST 7: Duration too large for any slot
# Covers: EC1
# ==================================================
def test_duration_too_large():
    day = date(2026, 4, 23)
    working = TimeWindow(time(9, 0), time(10, 0))

    busy = []
    duration = timedelta(minutes=120)

    out = suggest_slots(day, working, busy, duration, n=5)

    assert out == []


# ==================================================
# TEST 8 (NEW EDGE CASE): Candidate window eliminates all slots
# Covers: C5, AC7, EC3
# ==================================================
def test_candidate_window_eliminates_all_slots():
    day = date(2026, 4, 23)

    working = TimeWindow(time(9, 0), time(17, 0))
    candidate = TimeWindow(time(12, 0), time(12, 10))  # too small

    busy = []
    duration = timedelta(minutes=30)

    out = suggest_slots(
        day,
        working,
        busy,
        duration,
        n=5,
        candidate_window=candidate
    )

    assert out == []