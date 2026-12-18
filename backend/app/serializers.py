"""Turn database rows into JSON for one viewer.

Privacy is enforced HERE, on the server (NFR-09, NFR-10):
- an owner searching sees only the area and the day of a found item, never the exact
  place, the time or the finder;
- the finder is always "Anonymous finder"; the owner is always "Owner";
- the Security Office sees only the owner's initial;
- the pickup code is shown to the owner and to the Security Office only.
"""
from .catalog import CAT_NAMES, place_info, type_short
from .models import Case, FoundReport, LostReport, User
from .services.timeutil import day_start
from .services.workflow import chat_closed


def photo_url(photo_id: int | None) -> str | None:
    return f"/api/photos/{photo_id}" if photo_id else None


def user_json(u: User) -> dict:
    return {"id": u.id, "first": u.first, "label": u.label, "sub": u.sub, "initial": u.initial, "role": u.role}


def found_public(f: FoundReport) -> dict:
    """What an owner may see while searching."""
    cat = place_info(f.place)["cat"]
    return {"ref": f.ref, "photo": photo_url(f.photo_id), "type": f.type, "type_name": type_short(f.type),
            "colour": f.colour, "desc": f.desc, "area": CAT_NAMES.get(cat, "Campus"), "area_id": cat,
            "day": day_start(f.found_at)}


def found_full(f: FoundReport) -> dict:
    """For the finder who reported it, the verified owner, and the Security Office."""
    return {**found_public(f), "place": f.place, "found_at": f.found_at, "custody": f.custody, "status": f.status,
            "shelf": f.shelf, "created": f.created, "dropped_at": f.dropped_at}


def lost_json(l: LostReport) -> dict:
    return {"ref": l.ref, "type": l.type, "type_name": type_short(l.type), "colours": l.colours, "cats": l.cats,
            "blds": l.blds, "when_key": l.when_key, "when_from": l.when_from, "when_to": l.when_to,
            "desc": l.desc, "status": l.status, "created": l.created, "updated": l.updated}


def case_json(c: Case, viewer: User) -> dict:
    if viewer.id == c.owner_id:
        role = "owner"
    elif viewer.role == "officer":     # also when the officer logged the item themselves
        role = "officer"
    else:
        role = "finder"
    data = {
        "id": c.id, "role": role, "path": c.path, "status": c.status,
        "item": found_full(c.found),
        "slot": {"day": c.slot_day, "label": c.slot_label} if c.slot_day else None,
        "plan": {"place": c.plan_place, "time": c.plan_time} if c.plan_place else None,
        "events": [{"text": e.text, "at": e.at} for e in c.events],
        "resolved_at": c.resolved_at, "collected_at": c.collected_at,
        "chat_closed": chat_closed(c),
        "other": "Anonymous finder" if role == "owner" else "Owner",
    }
    if role in ("owner", "officer"):
        data["code"] = c.code
    if role == "officer":
        data["owner_initial"] = (c.owner.initial if c.owner else "?") + "."
    if role == "finder":
        data["item"]["shelf"] = ""
    return data
