"""Parameter validation: 14-day cap, edges, enum/bounds, downstream-call spy."""
import datetime as dt

from space_availability_tool import registry

TOOL = "space_availability_lookup"


def _args(**over):
    base = {
        "kind": "meeting_room",
        "date": "2026-12-01",
        "time_range": ["10:00", "11:00"],
    }
    base.update(over)
    return base


def test_range_over_14_days_rejected_with_zero_downstream():
    r = registry.execute(TOOL, _args(date=None, date_range=["2026-12-01", "2026-12-15"]))
    assert r["status"] == "INVALID_ARGS"
    assert "14" in r["error"]
    assert registry._downstream_calls == [], "invalid args must not reach any stub"


def test_exactly_14_days_passes():
    r = registry.execute(TOOL, _args(date=None, date_range=["2026-12-01", "2026-12-14"]))
    assert r["status"] == "ok"
    assert len(r["data"]["date"]) == 14


def test_start_after_end_rejected():
    r = registry.execute(TOOL, _args(date=None, date_range=["2026-12-10", "2026-12-05"]))
    assert r["status"] == "INVALID_ARGS"


def test_past_date_rejected():
    r = registry.execute(TOOL, _args(date="2026-11-15"))
    assert r["status"] == "INVALID_ARGS"


def test_date_and_range_mutually_exclusive():
    r = registry.execute(
        TOOL, _args(date="2026-12-01", date_range=["2026-12-01", "2026-12-03"]))
    assert r["status"] == "INVALID_ARGS"


def test_kind_enum_rejected():
    r = registry.execute(TOOL, _args(kind="meeting_hall"))
    assert r["status"] == "INVALID_ARGS"


def test_min_capacity_bounds():
    for bad in (0, 201, -5):
        r = registry.execute(TOOL, _args(min_capacity=bad))
        assert r["status"] == "INVALID_ARGS", f"min_capacity={bad} must fail"


def test_time_range_required_for_rooms():
    r = registry.execute(TOOL, _args(time_range=None))
    assert r["status"] == "INVALID_ARGS"
    assert "time_range" in r["error"]


def test_time_range_rejected_for_non_rooms():
    r = registry.execute(TOOL, _args(kind="workstation", time_range=["10:00", "11:00"]))
    assert r["status"] == "INVALID_ARGS"


def test_time_range_30min_alignment():
    r = registry.execute(TOOL, _args(time_range=["10:15", "11:30"]))
    assert r["status"] == "INVALID_ARGS"


def test_site_default_from_iam():
    r = registry.execute(TOOL, _args(min_capacity=25))
    assert r["status"] == "ok"
    assert r["data"]["reason"] == "capacity_insufficient"  # site-a max capacity is 20
    # default site came from S2-IAM stub: the stub was called with the IAM site id
    assert ("space_stub.list_rooms", ("site-demo-0001",)) in registry._downstream_calls


def test_unknown_feature_rejected():
    r = registry.execute(TOOL, _args(features=["VR一体机"]))
    assert r["status"] == "INVALID_ARGS"
