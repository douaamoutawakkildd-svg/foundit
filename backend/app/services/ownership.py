"""Ownership check (FR-24 to FR-29), rule-based.

After user testing we kept two quick questions that only the real owner can answer:
WHERE exactly the item was left and WHEN. The search results only show the area
("Classrooms & lecture halls") and the day, never the exact place or time, so the
answer cannot be copied from the screen. Two attempts per claim (FR-26), and a wrong
answer never reveals the right one (FR-27).
"""
from ..catalog import PLACE_NAMES, place_info
from .timeutil import HOUR

MAX_WINDOW = 12 * HOUR      # the owner must give a precise time (a part of a day)
EARLY_MARGIN = 1 * HOUR     # small mistakes are fine
LATE_MARGIN = 24 * HOUR     # the item is often found hours (or the next day) after it was lost


class InvalidAnswer(ValueError):
    pass


def check(found, place_answer: str, when_from: int, when_to: int) -> tuple[bool, bool]:
    """Return (place_ok, time_ok)."""
    if place_answer not in PLACE_NAMES:
        raise InvalidAnswer("Choose a place from the list.")
    if when_to <= when_from or when_to - when_from > MAX_WINDOW:
        raise InvalidAnswer("Choose one day and one part of the day.")

    real, said = place_info(found.place), place_info(place_answer)
    # Exact place, or the same building (people mix up two rooms or two floors).
    place_ok = said["name"] == real["name"] or (bool(real["bld"]) and said["bld"] == real["bld"])
    time_ok = when_from - EARLY_MARGIN <= found.found_at <= when_to + LATE_MARGIN
    return place_ok, time_ok
