"""Business workflow: reports, saved searches, claims, cases and notifications.

Routers stay thin: they check the request and call the functions in this file.
"""
import json
import secrets

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from .. import config
from ..catalog import SECURITY_OFFICE, type_noun
from ..models import Attempt, Case, CaseEvent, Claim, FoundReport, LostReport, Message, Notification, User
from . import matching, ownership
from .timeutil import DAY, now_ms

LF_BASE, FF_BASE = 2047, 7290   # first numbers: LF-2048, FF-7291


def next_ref(db: DB, model, prefix: str, base: int) -> str:
    """Next free reference number, e.g. LF-2048 (FR-12) or FF-7312 (FR-16)."""
    nums = [int(r[3:]) for r in db.scalars(select(model.ref)) if r[3:].isdigit()]
    return f"{prefix}-{max(nums + [base]) + 1}"


# ------------------------------------------------------------------ helpers

def notify(db: DB, user_id: str, title: str, body: str, icon: str = "bell", view: str = "", param: str = ""):
    db.add(Notification(user_id=user_id, title=title, body=body, icon=icon, link_view=view,
                        link_param=str(param), at=now_ms()))


def notify_officers(db: DB, title: str, body: str, icon: str, view: str, param: str = ""):
    for o in db.scalars(select(User).where(User.role == "officer")):
        notify(db, o.id, title, body, icon, view, param)


def event(db: DB, case: Case, text: str, at: int | None = None):
    db.add(CaseEvent(case_id=case.id, text=text, at=at or now_ms()))


def new_pickup_code(db: DB) -> str:
    while True:
        code = f"FI-{secrets.randbelow(9000) + 1000}"
        if not db.scalar(select(Case).where(Case.code == code)):
            return code


def found_by_ref(db: DB, ref: str) -> FoundReport:
    f = db.scalar(select(FoundReport).where(FoundReport.ref == ref.upper()))
    if not f:
        raise HTTPException(404, "This found report does not exist.")
    return f


def lost_by_ref(db: DB, ref: str) -> LostReport:
    l = db.scalar(select(LostReport).where(LostReport.ref == ref.upper()))
    if not l:
        raise HTTPException(404, "This lost report does not exist.")
    return l


def hidden_found_ids(db: DB, user_id: str) -> set[int]:
    """Items this user said are not theirs, or failed to prove."""
    rows = db.scalars(select(Claim.found_id).where(Claim.owner_id == user_id,
                                                   Claim.status.in_(["not_mine", "locked"])))
    return set(rows)


def searchable_found(db: DB, user: User) -> list[FoundReport]:
    """Found items an owner may see in search: open, not theirs, not dismissed."""
    hidden = hidden_found_ids(db, user.id)
    items = db.scalars(select(FoundReport).where(FoundReport.status == "open",
                                                 FoundReport.finder_id != user.id)
                       .order_by(FoundReport.found_at.desc()))
    return [f for f in items if f.id not in hidden]


# ------------------------------------------------------------------ found reports

def create_found(db: DB, user: User, *, photo_id: int, type: str, colour: str, desc: str, place: str,
                 found_at: int, custody: str, ai: dict | None = None) -> FoundReport:
    t = now_ms()
    officer = user.role == "officer"
    f = FoundReport(ref=next_ref(db, FoundReport, "FF", FF_BASE), finder_id=user.id, photo_id=photo_id, type=type, colour=colour, desc=desc.strip(),
                    place=place, found_at=min(found_at, t), status="open", created=t,
                    custody="at_security" if officer else ("to_security" if custody == "security" else "finder_keeps"),
                    dropped_at=t if officer else None,
                    shelf=f"Shelf C · Box {secrets.randbelow(9) + 1}" if officer else "",
                    ai_engine=(ai or {}).get("engine", ""), ai_type=(ai or {}).get("type", ""),
                    ai_colour=(ai or {}).get("colour", ""))
    db.add(f)
    db.flush()
    match_saved_searches(db, f)
    return f


def match_saved_searches(db: DB, f: FoundReport) -> int:
    """FR-20: tell owners with a saved search that a matching item was reported."""
    n = 0
    for l in db.scalars(select(LostReport).where(LostReport.status == "active", LostReport.owner_id != f.finder_id)):
        if f.id in hidden_found_ids(db, l.owner_id):
            continue
        if matching.is_exact(matching.lost_filters(l), f):
            n += 1
            notify(db, l.owner_id, f"New match for your {type_noun(l.type)}",
                   "A finder reported an item that fits your search. Review it privately.",
                   "sparkles", "lost", l.ref)
    if n and f.finder_id and db.get(User, f.finder_id).role != "officer":
        notify(db, f.finder_id, "Possible owner found",
               f"Someone is looking for an item like your {type_noun(f.type)} ({f.ref}). "
               "We're checking with them. You don't need to do anything yet.", "search-check", "fcase", f.ref)
    return n


def lost_matches(db: DB, l: LostReport) -> list[FoundReport]:
    owner = db.get(User, l.owner_id)
    fl = matching.lost_filters(l)
    return [f for f in searchable_found(db, owner) if matching.is_exact(fl, f)]


# ------------------------------------------------------------------ saved searches (lost reports)

def save_lost(db: DB, user: User, data: dict, lost: LostReport | None = None) -> LostReport:
    t = now_ms()
    if lost is None:
        lost = LostReport(ref=next_ref(db, LostReport, "LF", LF_BASE), owner_id=user.id, created=t, updated=t, status="active",
                          when_from=0, when_to=0)
        db.add(lost)
    lost.type = data["type"]
    lost.colours_json = json.dumps(data.get("colours") or [])
    lost.cats_json = json.dumps(data.get("cats") or [])
    lost.blds_json = json.dumps(data.get("blds") or [])
    lost.when_key = data.get("when_key") or ""
    lost.when_from, lost.when_to = data["when_from"], data["when_to"]
    lost.desc = (data.get("desc") or "").strip()
    lost.updated = t
    db.flush()
    return lost


# ------------------------------------------------------------------ claims and the ownership check

def start_claim(db: DB, user: User, found_ref: str, source: str, lost_ref: str | None) -> Claim:
    f = found_by_ref(db, found_ref)
    if f.finder_id == user.id:
        raise HTTPException(400, "You reported this item yourself.")
    existing = db.scalar(select(Claim).where(Claim.owner_id == user.id, Claim.found_id == f.id)
                         .order_by(Claim.id.desc()))
    if existing and existing.status in ("pending", "verified", "locked"):
        return existing
    if f.status != "open":
        raise HTTPException(409, "This item is no longer available.")
    week_ago = now_ms() - 7 * DAY
    locked = db.scalar(select(func.count(Claim.id)).where(Claim.owner_id == user.id, Claim.status == "locked",
                                                          Claim.created >= week_ago))
    if locked >= config.MAX_LOCKED_CLAIMS_PER_WEEK:
        raise HTTPException(429, "Too many failed checks this week. Please visit the Security Office "
                                 "in Building 9 with your student ID.")
    lost = lost_by_ref(db, lost_ref) if lost_ref else None
    if lost and lost.owner_id != user.id:
        lost = None
    c = Claim(owner_id=user.id, found_id=f.id, lost_id=lost.id if lost else None,
              source=source if source in ("filters", "ai", "alert") else "filters", created=now_ms())
    db.add(c)
    db.flush()
    return c


def not_mine(db: DB, user: User, found_ref: str):
    f = found_by_ref(db, found_ref)
    c = db.scalar(select(Claim).where(Claim.owner_id == user.id, Claim.found_id == f.id, Claim.status == "pending"))
    if c:
        c.status = "not_mine"
    elif not db.scalar(select(Claim).where(Claim.owner_id == user.id, Claim.found_id == f.id)):
        db.add(Claim(owner_id=user.id, found_id=f.id, status="not_mine", created=now_ms()))


def answer_claim(db: DB, user: User, claim: Claim, place: str, when_from: int, when_to: int) -> dict:
    if claim.owner_id != user.id:
        raise HTTPException(403, "This is not your claim.")
    if claim.status != "pending":
        raise HTTPException(409, "This check is already finished.")
    if claim.found.status != "open":
        claim.status = "closed"
        raise HTTPException(409, "This item is no longer available.")
    try:
        place_ok, time_ok = ownership.check(claim.found, place, when_from, when_to)
    except ownership.InvalidAnswer as e:
        raise HTTPException(422, str(e)) from e
    passed = place_ok and time_ok
    n = len(claim.attempts) + 1
    db.add(Attempt(claim_id=claim.id, n=n, place_answer=place, when_from=when_from, when_to=when_to,
                   place_ok=place_ok, time_ok=time_ok, passed=passed, at=now_ms()))
    if passed:
        claim.status = "verified"
        case = create_case(db, claim)
        return {"passed": True, "case_id": case.id, "attempts_left": 0, "locked": False}
    left = config.MAX_ATTEMPTS - n
    if left <= 0:
        claim.status = "locked"
    # FR-27: we never say which answer was wrong or what the right answer is.
    return {"passed": False, "case_id": None, "attempts_left": max(0, left), "locked": left <= 0}


def create_case(db: DB, claim: Claim) -> Case:
    f = claim.found
    t = now_ms()
    lost_id = claim.lost_id
    if lost_id is None:  # link an active saved search for the same kind of item, if any
        l = db.scalar(select(LostReport).where(LostReport.owner_id == claim.owner_id, LostReport.status == "active",
                                               LostReport.type == f.type))
        lost_id = l.id if l else None
    case = Case(claim_id=claim.id, owner_id=claim.owner_id, finder_id=f.finder_id, found_id=f.id, lost_id=lost_id,
                code=new_pickup_code(db), path="chat" if f.custody == "finder_keeps" else "security",
                status="verified", created=t)
    db.add(case)
    db.flush()
    event(db, case, "Found item reported", f.created)
    event(db, case, "Ownership verified privately", t)
    if f.dropped_at:
        event(db, case, "Dropped at Security Office", f.dropped_at)
    f.status = "verified"
    if lost_id:
        db.get(LostReport, lost_id).status = "verified"
    for other in db.scalars(select(Claim).where(Claim.found_id == f.id, Claim.id != claim.id,
                                                Claim.status == "pending")):
        other.status = "closed"
    finder = db.get(User, f.finder_id)
    if finder.role != "officer":
        if case.path == "chat":
            notify(db, finder.id, "Owner found", "The owner proved this item is theirs. Open the private chat "
                   "to plan the handover.", "circle-check", "fcase", f.ref)
        else:
            notify(db, finder.id, "Owner found", "The owner proved this item is theirs. " +
                   ("It is safe at the Security Office. Thank you!" if f.custody == "at_security"
                    else f"Please drop it at the Security Office in Building 9 (show {f.ref})."),
                   "circle-check", "fcase", f.ref)
    if case.path == "security":
        notify_officers(db, "Owner verified for an item", f"{f.ref}: {f.desc}. The owner will book a pickup.",
                        "user-check", "opickups")
    return case


# ------------------------------------------------------------------ getting the item back

def book_slot(db: DB, case: Case, day: int, label: str):
    case.slot_day, case.slot_label = day, label
    if case.status == "verified":
        case.status = "awaiting"
    event(db, case, "Pickup booked")
    notify_officers(db, "New pickup booked", f"{case.found.ref} · {label}", "calendar-clock", "opickups")


def finder_to_security(db: DB, f: FoundReport):
    if f.custody != "finder_keeps":
        return
    f.custody = "to_security"
    case = db.scalar(select(Case).where(Case.found_id == f.id, Case.status != "resolved"))
    if case:
        case.path = "security"
        event(db, case, "Finder chose the Security Office")
        notify(db, case.owner_id, "Your item is going to the Security Office",
               "The finder will drop it at Building 9. You can book a pickup time.", "building-2", "case", case.id)


def receive_drop(db: DB, f: FoundReport):
    if f.status == "resolved":
        raise HTTPException(409, "This item was already returned.")
    t = now_ms()
    f.custody, f.dropped_at = "at_security", t
    if not f.shelf:
        f.shelf = f"Shelf C · Box {secrets.randbelow(9) + 1}"
    case = db.scalar(select(Case).where(Case.found_id == f.id, Case.status != "resolved"))
    if case:
        case.path = "security"
        event(db, case, "Dropped at Security Office", t)
        notify(db, case.owner_id, "Your item is at the Security Office",
               f"Show pickup code {case.code} at Building 9.", "building-2", "case", case.id)
    finder = db.get(User, f.finder_id)
    if finder.role != "officer":
        notify(db, finder.id, "Drop-off confirmed", f"The Security Office received {f.ref}. Thank you!",
               "package-check", "fcase", f.ref)


def resolve_case(db: DB, case: Case, where: str):
    """FR-34: the case is resolved when the collection is confirmed."""
    if case.status == "resolved":
        return
    t = now_ms()
    case.status, case.resolved_at, case.collected_at = "resolved", t, where
    event(db, case, "Collection confirmed", t)
    event(db, case, "Case resolved", t + 1)
    db.add(Message(case_id=case.id, sender="sys", text="Case resolved. This chat closes in 24 hours.", at=t))
    f = case.found
    f.status = "resolved"
    if f.custody == "at_security":
        f.shelf = "Released"
    if case.lost_id:
        l = db.get(LostReport, case.lost_id)
        l.status, l.updated = "resolved", t
    noun = type_noun(f.type)
    notify(db, case.owner_id, f"Case resolved · your {noun} is back",
           f"Collected at {where}. No contact details were exchanged.", "party-popper", "resolved", case.id)
    finder = db.get(User, f.finder_id)
    if finder.role != "officer":
        notify(db, finder.id, "Case resolved", f"The owner got their {noun} back. Thank you for helping!",
               "heart-handshake", "fcase", f.ref)


def check_code(case: Case, code: str) -> bool:
    import re
    digits = re.sub(r"\D", "", code or "")
    return f"FI-{digits}" == case.code


def chat_closed(case: Case) -> bool:
    return case.status == "resolved" and now_ms() > (case.resolved_at or 0) + config.CHAT_CLOSE_AFTER_MS


SECURITY = SECURITY_OFFICE
