"""Thermostat weekly programs (T1/T2/T3).

The gateway sends a program as a JSON string: a list of 7 days, Monday first, each a list
of slots holding the level of that slot counted from 0 (0 = T1, 1 = T2, 2 = T3; an unused
program is all 0, and a 3 sent to the gateway is stored as 0). The helpers below work with
the levels 1, 2, 3 as the Vimar app names them: parse_week and format_week convert. The thermostats seen so
far use 72 slots of 20 minutes; the helpers take the slot length from the data. The three
temperatures come as a separate JSON list of 3 floats. Cooling has its own copy of both.
"""
from __future__ import annotations

import json
from typing import Any

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
LEVELS = (1, 2, 3)


def parse_week(value: Any) -> list[list[int]] | None:
    """The week as 7 lists of levels, or None when the value is missing or not a week."""
    try:
        week = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return None
    if not isinstance(week, list) or len(week) != len(DAYS):
        return None
    if not all(isinstance(day, list) and day and len(day) == len(week[0]) for day in week):
        return None
    try:
        week = [[int(level) + 1 for level in day] for day in week]
    except (TypeError, ValueError):
        return None
    if any(level not in LEVELS for day in week for level in day):
        return None
    return week


def format_week(week: list[list[int]]) -> str:
    """The week (levels 1-3) as the gateway writes it: levels from 0, no spaces."""
    if any(level not in LEVELS for day in week for level in day):
        raise ValueError("The levels must be 1, 2 or 3")
    return json.dumps([[level - 1 for level in day] for day in week], separators=(",", ":"))


def parse_setpoints(value: Any) -> list[float] | None:
    try:
        temps = json.loads(value) if isinstance(value, str) else value
        if isinstance(temps, list) and len(temps) == len(LEVELS):
            return [float(t) for t in temps]
    except (TypeError, ValueError):
        pass
    return None


def format_setpoints(temps: list[float]) -> str:
    return json.dumps([round(float(t), 1) for t in temps], separators=(",", ":"))


def week_as_text(week: list[list[int]]) -> list[str]:
    """One string per day, one digit per slot: compact enough for an entity attribute."""
    return ["".join(str(level) for level in day) for day in week]


def slot_minutes(slots: int) -> int:
    return 1440 // slots


def _minutes(text: str) -> int:
    hours, _, minutes = str(text).strip().partition(":")
    value = int(hours) * 60 + int(minutes or 0)
    if not 0 <= value <= 1440:
        raise ValueError(f"{text} is not a time of day")
    return value


def day_from_periods(periods: list[dict], base_level: int, slots: int) -> list[int]:
    """A day where every slot has base_level, except the periods given as
    {start: "06:00", end: "07:40", level: 2}. An end of "24:00" or "00:00" is midnight.
    Times must fall on the slot boundaries (every 20 minutes with 72 slots)."""
    if base_level not in LEVELS:
        raise ValueError("The level must be 1, 2 or 3")
    step = slot_minutes(slots)
    day = [base_level] * slots
    for period in periods:
        start, end, level = _minutes(period["start"]), _minutes(period["end"]), int(period["level"])
        if end == 0:
            end = 1440
        if level not in LEVELS:
            raise ValueError("The level must be 1, 2 or 3")
        if start % step or end % step:
            raise ValueError(f"Times must be multiples of {step} minutes")
        if end <= start:
            raise ValueError(f"The period {period['start']}–{period['end']} ends before it starts")
        for slot in range(start // step, end // step):
            day[slot] = level
    return day


def day_from_text(levels: str, slots: int) -> list[int]:
    text = "".join(str(levels).split())
    if len(text) != slots or any(c not in "123" for c in text):
        raise ValueError(f"The levels must be {slots} digits, each 1, 2 or 3")
    return [int(c) for c in text]


def merge_days(week: list[list[int]], days: list[str], day: list[int]) -> list[list[int]]:
    """The week with the given days replaced by day."""
    new = [list(d) for d in week]
    for name in days:
        new[DAYS.index(name)] = list(day)
    return new
