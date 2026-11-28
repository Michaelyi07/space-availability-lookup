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


def test_max_10_rooms_truncation(base_tuesday):
    """「最多 10 间」：>10 间匹配时必须截断到 10。"""
    import space_availability_tool.stubs.space_stub as stub

    added = []
    try:
        # fabricate 12 matching rooms (all free in the window) on site-demo-0002
        for i in range(12):
            rid = f"room-b-x{i:02d}"
            stub.ROOMS.append((rid, "site-demo-0002", f"测试间{i}", 3, 12, ["白板"]))
            added.append(rid)
        r = registry.execute(TOOL, {"kind": "meeting_room", "date": base_tuesday.isoformat(),
                                    "time_range": ["10:00", "11:00"],
                                    "site_id": "site-demo-0002", "min_capacity": 12})
        assert r["status"] == "ok"
        rooms = r["data"]["rooms"]
        assert len(rooms) == 10, f"must truncate to 10, got {len(rooms)}"
        # deterministic selection: ascending capacity, all capacity 12 -> stable subset of 10
        assert all(room["capacity"] >= 12 for room in rooms)
    finally:
        stub.ROOMS[:] = [r for r in stub.ROOMS if r[0] not in added]


def test_feature_mismatch_reason_is_explainable():
    """features 过滤导致空结果时 reason 必须可解释（不误标容量不足）"""
    r = registry.execute(TOOL, {"kind": "meeting_room", "date": "2026-12-01",
                                "time_range": ["10:00", "11:00"],
                                "site_id": "site-demo-0002", "features": ["茶水"]})
    assert r["status"] == "ok"
    assert r["data"]["rooms"] == []
    assert r["data"]["reason"] == "no_matching_features"
    assert r["data"]["reason"] != "capacity_insufficient"


def test_time_range_microsecond_bypass_rejected():
    r = registry.execute(TOOL, {"kind": "meeting_room", "date": "2026-12-01",
                                "time_range": ["10:00:00.500000", "11:00"]})
    assert r["status"] == "INVALID_ARGS"
