"""Security Office console (Building 9): look up codes, receive drop-offs, release items."""
import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from ..catalog import SECURITY_OFFICE
from ..database import get_db
from ..models import Case, FoundReport, LostReport, User
from ..schemas import CodeIn, ShelfIn
from ..security import officer
from ..serializers import case_json, found_full, lost_json
from ..services import workflow
from ..services.timeutil import day_start, now_ms

router = APIRouter(prefix="/api/officer", tags=["security office"])


def _found_row(db: DB, f: FoundReport, user: User) -> dict:
    case = db.scalar(select(Case).where(Case.found_id == f.id).order_by(Case.id.desc()))
    return {**found_full(f), "case": case_json(case, user) if case else None}


@router.get("/stats")
def stats(user: User = Depends(officer), db: DB = Depends(get_db)):
    custody = list(db.scalars(select(FoundReport).where(FoundReport.custody == "at_security",
                                                        FoundReport.status != "resolved")))
    open_cases = list(db.scalars(select(Case).where(Case.status != "resolved")))
    today = day_start(now_ms())
    month = day_start(now_ms()) - 30 * 86_400_000
    returned = db.query(Case).filter(Case.status == "resolved", Case.resolved_at >= month).count()
    return {
        "in_custody": len(custody),
        "pickups_today": sum(1 for c in open_cases if c.slot_day == today),
        "awaiting_owner": sum(1 for f in custody if f.status == "open"),
        "returned_30d": returned,
    }


def normalize_code(q: str) -> tuple[str | None, str] | None:
    s = re.sub(r"[\s._\-/#]", "", (q or "").upper())
    s = re.sub(r"^(LF|FF|FI)O", r"\g<1>0", s)            # the letter O typed instead of zero
    m = re.fullmatch(r"(LF|FF|FI)?(\d{4})", s)
    return (m.group(1), m.group(2)) if m else None


@router.get("/lookup")
def lookup(q: str, user: User = Depends(officer), db: DB = Depends(get_db)):
    c = normalize_code(q)
    if not c:
        raise HTTPException(400, "That does not look like a FoundIt code. Codes look like LF-2048, FF-7312 or FI-5814.")
    prefix, num = c
    hits = []
    if prefix in (None, "FI"):
        case = db.scalar(select(Case).where(Case.code == f"FI-{num}"))
        if case:
            hits.append({"kind": "FI", "case": case_json(case, user)})
    if prefix in (None, "FF"):
        f = db.scalar(select(FoundReport).where(FoundReport.ref == f"FF-{num}"))
        if f:
            hits.append({"kind": "FF", "item": _found_row(db, f, user)})
    if prefix in (None, "LF"):
        l = db.scalar(select(LostReport).where(LostReport.ref == f"LF-{num}"))
        if l:
            owner = db.get(User, l.owner_id)
            hits.append({"kind": "LF", "report": {**lost_json(l), "owner_initial": owner.initial + "."}})
    if not hits:
        raise HTTPException(404, f"No report or pickup code {(prefix + '-') if prefix else ''}{num} exists. "
                                 "Check the code with the student.")
    return {"hits": hits}


@router.get("/custody")
def custody(user: User = Depends(officer), db: DB = Depends(get_db)):
    rows = db.scalars(select(FoundReport).where(FoundReport.custody.in_(["at_security", "to_security"]),
                                                FoundReport.status != "resolved").order_by(FoundReport.created.desc()))
    return [_found_row(db, f, user) for f in rows]


@router.get("/pickups")
def pickups(user: User = Depends(officer), db: DB = Depends(get_db)):
    rows = db.scalars(select(Case).where(Case.path == "security", Case.status != "resolved"))
    out = [case_json(c, user) for c in rows]
    return sorted(out, key=lambda c: (c["slot"] or {}).get("day") or 9e15)


@router.get("/history")
def history(user: User = Depends(officer), db: DB = Depends(get_db)):
    rows = db.scalars(select(Case).where(Case.status == "resolved").order_by(Case.resolved_at.desc()).limit(50))
    return [case_json(c, user) for c in rows]


@router.post("/receive/{ref}")
def receive(ref: str, user: User = Depends(officer), db: DB = Depends(get_db)):
    f = workflow.found_by_ref(db, ref)
    workflow.receive_drop(db, f)
    db.commit()
    return _found_row(db, f, user)


@router.post("/shelf/{ref}")
def set_shelf(ref: str, body: ShelfIn, user: User = Depends(officer), db: DB = Depends(get_db)):
    f = workflow.found_by_ref(db, ref)
    f.shelf = body.shelf.strip()
    db.commit()
    return _found_row(db, f, user)


@router.post("/release/{case_id}")
def release(case_id: int, body: CodeIn, user: User = Depends(officer), db: DB = Depends(get_db)):
    """Release an item: only with the owner's pickup code (the owner is already verified)."""
    c = db.get(Case, case_id)
    if not c:
        raise HTTPException(404, "Case not found.")
    if c.found.custody != "at_security":
        raise HTTPException(409, "This item has not been dropped at the Security Office yet.")
    if not workflow.check_code(c, body.code):
        raise HTTPException(400, "That pickup code doesn't match this item. Do not release it.")
    workflow.resolve_case(db, c, SECURITY_OFFICE)
    db.commit()
    return case_json(c, user)
