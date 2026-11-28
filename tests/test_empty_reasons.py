"""AC3: insufficient capacity and no-free-slots both return [] with a reason."""
import datetime as dt

from space_availability_tool import registry
from space_availability_tool.stubs import space_stub

TOOL = "space_availability_lookup"


def test_capacity_insufficient_returns_empty_with_reason():
    # site-demo-0001 largest room seats 20 -> 25 seats is insufficient
    r = registry.execute(TOOL, {"kind": "meeting_room", "date": "2026-12-01",
                                "time_range": ["10:00", "11:00"], "min_capacity": 25})
    assert r["status"] == "ok"
    assert r["data"]["rooms"] == []
    assert r["data"]["reason"] == "capacity_insufficient"


def test_no_free_slots_returns_empty_with_reason(base_tuesday, book_room_all_day):
    # site-demo-0002 rooms max 12 seats; book every room in site B for the whole afternoon
    for room_id in ("room-b-101", "room-b-201", "room-b-202"):
        book_room_all_day(room_id, base_tuesday, 13 * 60, 18 * 60)
    r = registry.execute(TOOL, {"kind": "meeting_room", "date": base_tuesday.isoformat(),
                                "time_range": ["13:00", "18:00"],
                                "site_id": "site-demo-0002", "min_capacity": 4})
    assert r["status"] == "ok"
    assert r["data"]["rooms"] == []
    assert r["data"]["reason"] == "no_free_slots"


def test_workstation_capacity_insufficient_reason():
    # site-demo-0001 floor 4 has 0 free; total 7 free -> asking 8 is insufficient
    r = registry.execute(TOOL, {"kind": "workstation", "date": "2026-12-01",
                                "min_capacity": 8})
    assert r["status"] == "ok"
    assert r["data"]["workstations"] == []
    assert r["data"]["reason"] == "capacity_insufficient"


def test_mixed_case_partial_match_excludes_below_capacity(base_tuesday):
    # afternoon of next Tuesday: 大会议室 (12) fully booked; 16/20-seat rooms free
    r = registry.execute(TOOL, {"kind": "meeting_room", "date": base_tuesday.isoformat(),
                                "time_range": ["12:00", "18:00"], "min_capacity": 10})
    assert r["status"] == "ok"
    rooms = r["data"]["rooms"]
    ids = [x["room_id"] for x in rooms]
    assert "room-a-201" not in ids, "booked room must be excluded"
    assert "room-a-202" in ids and "room-a-203" in ids
    assert len(rooms) <= 10
    for room in rooms:
        assert room["free_slots"], "returned rooms must have free slots"
