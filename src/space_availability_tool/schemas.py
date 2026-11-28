"""Parameter schemas for space_availability_lookup (validation before any downstream call)."""
from __future__ import annotations

import datetime as dt
import os
from typing import Literal

from pydantic import BaseModel, field_validator, model_validator

MAX_RANGE_DAYS = 14
KIND = Literal["meeting_room", "workstation", "private_office"]


def today() -> dt.date:
    """Fictional calendar anchor of the stub platform (not the real clock).

    All date logic (past-date validation, occupancy seed, fixtures) is computed
    relative to this anchor; it never changes with the machine date, so the
    suite is deterministic on any run date.
    """
    raw = os.environ.get("SPACE_TOOL_TODAY", "2026-11-30")
    return dt.date.fromisoformat(raw)


class LookupArgs(BaseModel):
    kind: KIND
    site_id: str | None = None
    date: dt.date | None = None
    date_range: tuple[dt.date, dt.date] | None = None
    time_range: tuple[dt.time, dt.time] | None = None
    min_capacity: int | None = None
    features: list[str] | None = None

    @field_validator("min_capacity")
    @classmethod
    def _capacity_bounds(cls, v: int | None) -> int | None:
        if v is not None and not (1 <= v <= 200):
            raise ValueError("min_capacity must be within 1-200")
        return v

    @field_validator("time_range")
    @classmethod
    def _slot_alignment(cls, v: tuple[dt.time, dt.time] | None) -> tuple[dt.time, dt.time] | None:
        if v is None:
            return v
        start, end = v
        if (start.minute % 30 or start.second or start.microsecond) or (
            end.minute % 30 or end.second or end.microsecond
        ):
            raise ValueError("time_range must align to 30-minute slots")
        if start >= end:
            raise ValueError("time_range start must be before end")
        return v

    @model_validator(mode="after")
    def _cross_field(self) -> "LookupArgs":
        if self.date is None and self.date_range is None:
            raise ValueError("either date or date_range is required")
        if self.date is not None and self.date_range is not None:
            raise ValueError("date and date_range are mutually exclusive")
        if self.date_range is not None:
            start, end = self.date_range
            if start > end:
                raise ValueError("date_range start must not be after end")
            if start < today():
                raise ValueError("date_range must not start in the past")
            if (end - start).days + 1 > MAX_RANGE_DAYS:
                raise ValueError(f"date_range must not exceed {MAX_RANGE_DAYS} days")
        elif self.date is not None:
            if self.date < today():
                raise ValueError("date must not be in the past")
        if self.kind == "meeting_room" and self.time_range is None:
            raise ValueError("time_range is required for meeting_room queries")
        if self.kind != "meeting_room" and self.time_range is not None:
            raise ValueError("time_range only applies to meeting_room queries")
        return self

    @property
    def days(self) -> list[dt.date]:
        if self.date is not None:
            return [self.date]
        start, end = self.date_range  # type: ignore[misc]
        return [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
