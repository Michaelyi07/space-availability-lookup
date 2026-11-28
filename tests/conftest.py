"""Shared fixtures: fictional baseline date, site resolution, busy-slot surgery."""
import datetime as dt

import pytest

from space_availability_tool import registry
from space_availability_tool.stubs import space_stub


@pytest.fixture(autouse=True)
def clean_spy():
    registry._downstream_calls.clear()
    yield
    registry._downstream_calls.clear()


@pytest.fixture()
def base_tuesday() -> dt.date:
    """Next Tuesday relative to the fictional baseline (SPACE_TOOL_TODAY, default 2026-11-30 Monday)."""
    base = dt.date.fromisoformat(__import__("os").environ.get("SPACE_TOOL_TODAY", "2026-11-30"))
    offset = (1 - base.weekday()) % 7 or 7
    return base + dt.timedelta(days=offset)


@pytest.fixture()
def book_room_all_day():
    """Helper: book a room for a whole day window, restore after test."""
    added: list[tuple[str, dt.date, int]] = []

    def _book(room_id: str, day: dt.date, start_min: int, end_min: int):
        for m in range(start_min, end_min, space_stub.SLOT):
            entry = (room_id, day, m)
            space_stub.BUSY_SLOTS.add(entry)
            added.append(entry)

    yield _book
    for entry in added:
        space_stub.BUSY_SLOTS.discard(entry)
