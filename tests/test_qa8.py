"""AC4 + scope sentence 13: 8 fictional Q&A fixtures through the executor entry.

Covers the three mandated cases: cross-day range, insufficient capacity, no
free slots — plus room slotting, floor desk counts, feature filtering, office
area ranges and the price-question refusal branch.
"""
from space_availability_tool import registry

TOOL = "space_availability_lookup"


def _room_query(**over):
    base = {"kind": "meeting_room", "date": "2026-12-01", "time_range": ["10:00", "11:00"]}
    base.update(over)
    return base


def test_qa1_meeting_room_12p_next_tuesday_afternoon(base_tuesday):
    """「下周二下午有没有能坐 12 人的会议室」"""
    r = registry.execute(TOOL, _room_query(
        date=base_tuesday.isoformat(), time_range=["12:00", "18:00"], min_capacity=12))
    assert r["status"] == "ok"
    rooms = r["data"]["rooms"]
    assert rooms, "12-seat rooms must exist next Tuesday afternoon"
    assert all(room["capacity"] >= 12 for room in rooms)
    for room in rooms:
        for slot in room["free_slots"]:
            assert slot["start"] >= "12:00" and slot["end"] <= "18:00"
    # 大会议室 (12p) is fully booked that afternoon -> excluded
    assert "room-a-201" not in [x["room_id"] for x in rooms]


def test_qa2_free_desks_on_3rd_floor():
    """「3 楼还有几个空工位」"""
    r = registry.execute(TOOL, {"kind": "workstation", "date": "2026-12-01"})
    assert r["status"] == "ok"
    body = r["data"]["workstations"][0]
    floor3 = [f for f in body["by_floor"] if f["floor"] == 3]
    assert floor3 and floor3[0]["free_count"] == 7
    assert body["available_count"] == 7
    assert body["earliest_move_in"]
    assert body["area_min_sqm"] <= body["area_max_sqm"]


def test_qa3_feature_filter_video_conference():
    """投影/视频会议 features 字典过滤"""
    r = registry.execute(TOOL, _room_query(time_range=["10:00", "11:30"], features=["视频会议"]))
    assert r["status"] == "ok"
    rooms = r["data"]["rooms"]
    assert rooms, "video rooms exist on 2026-12-01 morning"
    assert all("视频会议" in room["features"] for room in rooms)


def test_qa4_date_range_spanning_a_weekend():
    """跨天：date_range 跨周末（12-05 周六 .. 12-11 周五）"""
    r = registry.execute(TOOL, {"kind": "workstation",
                                "date_range": ["2026-12-05", "2026-12-11"]})
    assert r["status"] == "ok"
    dates = r["data"]["date"]
    assert len(dates) == 7
    assert "2026-12-05" in dates and "2026-12-06" in dates  # Sat & Sun included


def test_qa5_private_office_area_range():
    """独立办公室返回可用数量、可入驻日期与面积区间"""
    r = registry.execute(TOOL, {"kind": "private_office", "date": "2026-12-01"})
    assert r["status"] == "ok"
    body = r["data"]["private_offices"][0]
    assert body["available_count"] == 3
    assert body["area_min_sqm"] == 25 and body["area_max_sqm"] == 60
    assert body["earliest_move_in"] == "2026-12-01"


def test_qa6_capacity_insufficient_reason():
    """容量不足 → 空列表 + reason"""
    r = registry.execute(TOOL, _room_query(min_capacity=25))
    assert r["status"] == "ok"
    assert r["data"]["rooms"] == []
    assert r["data"]["reason"] == "capacity_insufficient"


def test_qa7_no_free_slots_reason(base_tuesday, book_room_all_day):
    """无空闲 → 空列表 + reason"""
    for room_id in ("room-b-101", "room-b-201", "room-b-202"):
        book_room_all_day(room_id, base_tuesday, 13 * 60, 18 * 60)
    r = registry.execute(TOOL, _room_query(
        date=base_tuesday.isoformat(), time_range=["13:00", "18:00"],
        site_id="site-demo-0002", min_capacity=4))
    assert r["status"] == "ok"
    assert r["data"]["rooms"] == []
    assert r["data"]["reason"] == "no_free_slots"


def test_qa8_price_question_refusal():
    """问价 → 固定话术 + 空结果"""
    r = registry.answer_price_question()
    assert r["results"] == []
    assert r["notice"] == "价格以报价单为准，可通过招商 AI 起草报价单。"
