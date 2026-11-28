"""Tool implementation: space_availability_lookup (read-only).

No pricing data exists in any response type (type-level absence, not filtering).
Empty results always carry an explainable reason.
"""
from __future__ import annotations

import datetime as dt

from .schemas import LookupArgs
from .stubs import iam_stub, space_stub

PRICE_QUESTION_ANSWER = "价格以报价单为准，可通过招商 AI 起草报价单。"
REASON_CAPACITY = "capacity_insufficient"
REASON_NO_FREE_SLOTS = "no_free_slots"
REASON_NO_FEATURE = "no_matching_features"
MAX_ROOMS = 10


def lookup(args: LookupArgs) -> dict:
    """Pure read-only lookup. Raises ValueError for invalid args (rejected before
    any downstream call)."""
    for f in args.features or []:
        if f not in space_stub.FEATURE_DICTIONARY:
            raise ValueError(f"unknown feature: {f} (must be taken from the feature dictionary)")
    site_id = args.site_id or iam_stub.get_current_site()

    if args.kind == "meeting_room":
        return _lookup_rooms(args, site_id)
    if args.kind == "workstation":
        return _lookup_workstations(args, site_id)
    return _lookup_offices(args, site_id)


def _lookup_rooms(args: LookupArgs, site_id: str) -> dict:
    from .registry import record_downstream

    record_downstream("space_stub.list_rooms", site_id)
    rooms = space_stub.list_rooms(site_id)
    cap = args.min_capacity
    if cap is not None:
        rooms = [r for r in rooms if r["capacity"] >= cap]
    for f in args.features or []:
        rooms = [r for r in rooms if f in r["features"]]
    if not rooms:
        # distinguish explainable reasons: capacity vs feature mismatch
        cap_only = [
            r for r in space_stub.list_rooms(site_id)
            if cap is None or r["capacity"] >= cap
        ]
        reason = REASON_NO_FEATURE if args.features and cap_only else REASON_CAPACITY
        return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
                "rooms": [], "reason": reason}

    window = args.time_range  # validated required for rooms
    day_slots: dict[str, dict] = {}
    for r in rooms:
        merged: list[dict] = []
        for day in args.days:
            for slot in space_stub.free_slots(r["room_id"], day, window):
                merged.append({"date": day.isoformat(), **slot})
        if merged:
            day_slots[r["room_id"]] = {"room": r, "free_slots": merged}

    if not day_slots:
        return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
                "rooms": [], "reason": REASON_NO_FREE_SLOTS}

    matched = sorted(day_slots.values(), key=lambda e: e["room"]["capacity"])[:MAX_ROOMS]
    return {
        "kind": args.kind,
        "date": [d.isoformat() for d in args.days],
        "rooms": [
            {
                "room_id": e["room"]["room_id"],
                "name": e["room"]["name"],
                "floor": e["room"]["floor"],
                "capacity": e["room"]["capacity"],
                "features": e["room"]["features"],
                "free_slots": e["free_slots"],
            }
            for e in matched
        ],
    }


def _lookup_workstations(args: LookupArgs, site_id: str) -> dict:
    from .registry import record_downstream

    record_downstream("space_stub.workstation_summary", site_id)
    summary = space_stub.workstation_summary(site_id)
    if not summary or summary[0].get("available_count", 0) == 0:
        return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
                "workstations": [], "reason": REASON_CAPACITY}
    body = summary[0]
    if args.min_capacity is not None and body["available_count"] < args.min_capacity:
        return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
                "workstations": [], "reason": REASON_CAPACITY}
    return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
            "workstations": [{
                "available_count": body["available_count"],
                "earliest_move_in": body["earliest_move_in"],
                "area_min_sqm": body["area_min_sqm"],
                "area_max_sqm": body["area_max_sqm"],
                "by_floor": body["by_floor"],
            }]}


def _lookup_offices(args: LookupArgs, site_id: str) -> dict:
    from .registry import record_downstream

    record_downstream("space_stub.private_office_summary", site_id)
    summary = space_stub.private_office_summary(site_id)
    if not summary or summary[0].get("available_count", 0) == 0:
        return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
                "private_offices": [], "reason": REASON_CAPACITY}
    body = summary[0]
    if args.min_capacity is not None and body["available_count"] < args.min_capacity:
        return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
                "private_offices": [], "reason": REASON_CAPACITY}
    return {"kind": args.kind, "date": [d.isoformat() for d in args.days],
            "private_offices": [{
                "available_count": body["available_count"],
                "earliest_move_in": body["earliest_move_in"],
                "area_min_sqm": body["area_min_sqm"],
                "area_max_sqm": body["area_max_sqm"],
            }]}


def price_question_response() -> dict:
    """Fixed refusal branch for pricing questions: empty results + fixed line."""
    return {"results": [], "notice": PRICE_QUESTION_ANSWER}
