"""Matching rules (FR-19, FR-21).

Filters are simple rules: they are fast, free and predictable. The owner's four filters
(item, colour, place, time) are compared with each found report. The "similar items"
score at the bottom is the free fallback used when the Gemini AI is not available.
"""
from dataclasses import dataclass, field

from ..catalog import CAT_NAMES, NEAR_COLOURS, place_info
from .timeutil import DAY, HOUR, MIN

# The owner may report a rough time; the item can be found up to 3 days later.
EARLY_MARGIN = 15 * MIN
LATE_MARGIN = 72 * HOUR

# Areas that are next to each other on campus (used for "near your places").
NEAR_CATS = {
    "class": {"labs", "offices", "library"},
    "labs": {"class", "offices"},
    "offices": {"class", "labs"},
    "library": {"class", "center"},
    "food": {"center"},
    "center": {"food", "library"},
    "dorms": {"sports", "outdoors"},
    "sports": {"dorms", "outdoors"},
    "outdoors": {"dorms", "sports", "security"},
    "security": {"outdoors"},
}


@dataclass
class Filters:
    type: str | None = None
    colours: list[str] = field(default_factory=list)
    cats: list[str] = field(default_factory=list)
    blds: list[str] = field(default_factory=list)
    when_from: int | None = None
    when_to: int | None = None
    text: str = ""


def type_aligned(f: Filters, item) -> bool:
    return not f.type or f.type == item.type


def colour_aligned(f: Filters, item) -> bool:
    return not f.colours or item.colour in f.colours


def place_aligned(f: Filters, item) -> bool:
    cats = [c for c in f.cats if c]
    if not cats or "unknown" in cats:
        return True
    p = place_info(item.place)
    if p["cat"] not in cats:
        return False
    blds = [b for b in f.blds if b and b != "Not sure"]
    if p["cat"] == "class" and blds:
        return p["bld"] in blds
    return True


def time_aligned(f: Filters, item) -> bool:
    if f.when_from is None or f.when_to is None:
        return True
    return f.when_from - EARLY_MARGIN <= item.found_at <= f.when_to + LATE_MARGIN


def alignment(f: Filters, item) -> dict:
    return {
        "type": type_aligned(f, item),
        "colour": colour_aligned(f, item),
        "place": place_aligned(f, item),
        "time": time_aligned(f, item),
    }


def is_exact(f: Filters, item) -> bool:
    return all(alignment(f, item).values())


# ---------------------------------------------------------------- similar items (fallback)

_STOP = set("a an the and or of on in at to it its is was my me i with for some this that has have one very just "
            "small little big really thing item".split())
_SYN = {
    "sticker": "label", "stickers": "label", "tag": "label", "label": "label",
    "flash": "usb", "stick": "usb", "pendrive": "usb", "thumb": "usb",
    "lid": "cap", "cover": "cap", "gray": "grey", "dark": "black",
    "earbuds": "earphone", "earphones": "earphone", "airpods": "earphone", "headset": "headphone",
    "cellphone": "phone", "mobile": "phone", "iphone": "phone", "smartphone": "phone",
    "keychain": "keyring", "lanyard": "keyring",
}


def tokens(s: str) -> set[str]:
    import re
    words = re.sub(r"[^a-z0-9\s-]", " ", (s or "").lower()).split()
    out = set()
    for w in words:
        w = _SYN.get(w) or _SYN.get(w.rstrip("s")) or re.sub(r"(ing|ed|es|s)$", "", w)
        if len(w) > 1 and w not in _STOP:
            out.add(w)
    return out


def text_similarity(a: str, b: str) -> float:
    """Dice coefficient between two descriptions, 0..1."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    return 2 * len(ta & tb) / (len(ta) + len(tb))


def _colour_part(f: Filters, item) -> tuple[int, tuple]:
    if not f.colours:
        return 15, ("ok", f"Colour: {item.colour}")
    if item.colour in f.colours:
        return 25, ("ok", f"Same colour: {item.colour}")
    if any(item.colour in NEAR_COLOURS.get(c, []) for c in f.colours):
        return 15, ("near", f"Similar colour: {item.colour}")
    return 0, ("no", f"Different colour: {item.colour}")


def _place_part(f: Filters, item) -> tuple[int, tuple]:
    p = place_info(item.place)
    area = CAT_NAMES.get(p["cat"], "campus")
    if place_aligned(f, item):
        return 20, ("ok", f"In your places: {area}")
    cats = set(f.cats)
    if p["cat"] in cats:  # right area, other building
        return 14, ("near", f"Near your places: another building in {area}")
    if any(p["cat"] in NEAR_CATS.get(c, set()) for c in cats):
        return 9, ("near", f"Near your places: {area}")
    return 2, ("no", f"Found somewhere else: {area}")


def _time_part(f: Filters, item) -> tuple[int, tuple]:
    if time_aligned(f, item):
        return 15, ("ok", "Found in your time window")
    if f.when_from is None:
        return 10, ("ok", "Time not given")
    gap = (f.when_from - item.found_at) if item.found_at < f.when_from else (item.found_at - f.when_to - LATE_MARGIN)
    if gap <= DAY:
        return 9, ("near", "Found a day earlier or later")
    if gap <= 4 * DAY:
        return 4, ("near", "Found a few days away from your time")
    return 0, ("no", "Found far from your time")


def similarity(f: Filters, item) -> dict:
    """Rule-based closeness score (0-100) with human-readable reasons."""
    score = 40 if type_aligned(f, item) else 10
    reasons = [("ok", "Same kind of item") if type_aligned(f, item) else ("no", "Different kind of item")]
    for part in (_colour_part, _place_part, _time_part):
        pts, reason = part(f, item)
        score += pts
        reasons.append(reason)
    if f.text:
        score = round(score * 0.85 + 15 * text_similarity(f.text, item.desc))
    return {"score": min(97, int(score)), "reasons": [{"level": r[0], "text": r[1]} for r in reasons]}


def lost_filters(lost) -> Filters:
    return Filters(type=lost.type, colours=lost.colours, cats=lost.cats, blds=lost.blds,
                   when_from=lost.when_from, when_to=lost.when_to, text=lost.desc)
