"""S2-SPACE interface stub: 2 fictional sites' listings and occupancy.

Integration point: replace with the real S2-SPACE housing + occupancy API.
Data is fictional (no real personal/enterprise info). No pricing data exists
anywhere in this stub by design.
"""
from __future__ import annotations

import datetime as dt
import os

FLOOR_SITES = {
    "site-demo-0001": "示例空间一号站",
    "site-demo-0002": "示例空间二号站",
}

FEATURE_DICTIONARY = ["投影", "视频会议", "白板", "电话亭", "茶水"]

# meeting rooms: (room_id, site_id, name, floor, capacity, features)
ROOMS = [
    ("room-a-101", "site-demo-0001", "会议室 A", 1, 4, ["投影"]),
    ("room-a-102", "site-demo-0001", "会议室 B", 1, 8, ["投影", "白板"]),
    ("room-a-201", "site-demo-0001", "大会议室", 2, 12, ["投影", "视频会议", "白板"]),
    ("room-a-202", "site-demo-0001", "董事会室", 2, 16, ["投影", "视频会议", "白板", "茶水"]),
    ("room-a-203", "site-demo-0001", "路演厅", 2, 20, ["投影", "视频会议"]),
    ("room-b-101", "site-demo-0002", "洽谈室", 1, 6, ["白板"]),
    ("room-b-201", "site-demo-0002", "多功能厅", 2, 12, ["投影", "视频会议", "白板"]),
    ("room-b-202", "site-demo-0002", "视频会议室", 2, 10, ["视频会议"]),
]

# workstations: (site_id, floor, free_count, earliest_move_in, area_min, area_max)
WORKSTATIONS = [
    ("site-demo-0001", 3, 7, dt.date(2026, 12, 1), 4, 6),
    ("site-demo-0001", 4, 0, dt.date(2026, 12, 15), 4, 6),
    ("site-demo-0002", 1, 12, dt.date(2026, 12, 3), 5, 8),
]

# private offices: (site_id, free_count, earliest_move_in, area_min, area_max)
PRIVATE_OFFICES = [
    ("site-demo-0001", 3, dt.date(2026, 12, 1), 25, 60),
    ("site-demo-0002", 2, dt.date(2026, 12, 10), 30, 80),
]

# occupancy: set of (room_id, date, slot_start_minute) that are BOOKED.
# Slots are 30-minute granularity, 09:00-18:00 -> minutes 540..1080 step 30.
BUSY_SLOTS: set[tuple[str, dt.date, int]] = set()


def _seed_occupancy() -> None:
    """Seed a deterministic fictional booking pattern (afternoon of next Tuesday
    fully booked in 大会议室; scattered bookings elsewhere)."""
    base = dt.date.fromisoformat(os.environ.get("SPACE_TOOL_TODAY", "2026-11-30"))
    # next Tuesday relative to base (base itself is a Monday in fixtures)
    offset = (1 - base.weekday()) % 7 or 7  # weekday(): Mon=0; Tuesday=1
    next_tuesday = base + dt.timedelta(days=offset)
    # 大会议室 fully booked that afternoon (12:00-18:00)
    for m in range(720, 1080, 30):
        BUSY_SLOTS.add(("room-a-201", next_tuesday, m))
    # 视频会议室 booked 10:00-11:00 same day
    for m in (600, 630):
        BUSY_SLOTS.add(("room-b-202", next_tuesday, m))


_seed_occupancy()

DAY_START = 9 * 60
DAY_END = 18 * 60
SLOT = 30


def list_rooms(site_id: str) -> list[dict]:
    return [
        {"room_id": rid, "name": name, "floor": floor, "capacity": cap, "features": list(feats)}
        for rid, sid, name, floor, cap, feats in ROOMS
        if sid == site_id
    ]


def busy_slots(room_id: str, day: dt.date) -> set[int]:
    return {m for (r, d, m) in BUSY_SLOTS if r == room_id and d == day}


def free_slots(room_id: str, day: dt.date, window: tuple[dt.time, dt.time]) -> list[dict]:
    """Free 30-min slots within the query window for one room on one day."""
    w_start = window[0].hour * 60 + window[0].minute
    w_end = window[1].hour * 60 + window[1].minute
    busy = busy_slots(room_id, day)
    free: list[dict] = []
    run_start: int | None = None
    for m in range(w_start, w_end, SLOT):
        is_free = m not in busy and DAY_START <= m and m + SLOT <= DAY_END
        if is_free and run_start is None:
            run_start = m
        if not is_free and run_start is not None:
            free.append(_slot(run_start, m))
            run_start = None
    if run_start is not None:
        free.append(_slot(run_start, w_end))
    return free


def _slot(start_min: int, end_min: int) -> dict:
    return {
        "start": f"{start_min // 60:02d}:{start_min % 60:02d}",
        "end": f"{end_min // 60:02d}:{end_min % 60:02d}",
    }


def workstation_summary(site_id: str) -> list[dict]:
    rows = [w for w in WORKSTATIONS if w[0] == site_id]
    if not rows:
        return []
    free = sum(r[2] for r in rows)
    move_ins = sorted({r[3].isoformat() for r in rows if r[2] > 0})
    areas = [r for r in rows if r[2] > 0]
    if not areas:
        return [{"floor": r[1], "free": 0} for r in rows]
    return [{
        "available_count": free,
        "earliest_move_in": move_ins[0],
        "area_min_sqm": min(r[4] for r in areas),
        "area_max_sqm": max(r[5] for r in areas),
        "by_floor": [{"floor": r[1], "free_count": r[2]} for r in rows],
    }]


def private_office_summary(site_id: str) -> list[dict]:
    rows = [r for r in PRIVATE_OFFICES if r[0] == site_id]
    if not rows:
        return []
    free = sum(r[1] for r in rows)
    if free == 0:
        return [{"available_count": 0}]
    return [{
        "available_count": free,
        "earliest_move_in": min(r[2] for r in rows if r[1] > 0).isoformat(),
        "area_min_sqm": min(r[3] for r in rows if r[1] > 0),
        "area_max_sqm": max(r[4] for r in rows if r[1] > 0),
    }]
