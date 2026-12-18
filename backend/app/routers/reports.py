"""Found reports, search (rules + AI fallback) and saved searches (lost reports)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from ..catalog import CAT_NAMES, place_info
from ..database import get_db
from ..models import Case, FoundReport, LostReport, Photo, User
from ..schemas import FoundIn, LostIn, SearchIn
from ..security import current_user, member
from ..serializers import case_json, found_full, found_public, lost_json
from ..services import ai, matching, workflow

router = APIRouter(prefix="/api", tags=["reports"])


# ------------------------------------------------------------------ found items

@router.post("/found")
def report_found(body: FoundIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    photo = db.get(Photo, body.photo_id)
    if not photo or photo.uploader_id != user.id:
        raise HTTPException(400, "Add a photo first.")       # FR-14: a photo is required
    ai_guess = {"engine": body.ai_engine, "type": body.ai_type, "colour": body.ai_colour}
    f = workflow.create_found(db, user, photo_id=photo.id, type=body.type, colour=body.colour, desc=body.desc,
                              place=body.place, found_at=body.found_at, custody=body.custody, ai=ai_guess)
    db.commit()
    return found_full(f)


@router.get("/found/mine")
def my_found(user: User = Depends(member), db: DB = Depends(get_db)):
    rows = db.scalars(select(FoundReport).where(FoundReport.finder_id == user.id).order_by(FoundReport.created.desc()))
    return [found_full(f) for f in rows]


@router.get("/found/{ref}")
def found_detail(ref: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    f = workflow.found_by_ref(db, ref)
    if f.finder_id != user.id and user.role != "officer":
        raise HTTPException(403, "Only the finder can see this report.")
    case = db.scalar(select(Case).where(Case.found_id == f.id).order_by(Case.id.desc()))
    return {"item": found_full(f), "case": case_json(case, user) if case else None,
            "owner_looking": bool(f.status == "open" and _someone_looking(db, f))}


def _someone_looking(db: DB, f: FoundReport) -> bool:
    for l in db.scalars(select(LostReport).where(LostReport.status == "active", LostReport.owner_id != f.finder_id)):
        if matching.is_exact(matching.lost_filters(l), f):
            return True
    return False


@router.post("/found/{ref}/to-security")
def found_to_security(ref: str, user: User = Depends(member), db: DB = Depends(get_db)):
    f = workflow.found_by_ref(db, ref)
    if f.finder_id != user.id:
        raise HTTPException(403, "Only the finder can do this.")
    workflow.finder_to_security(db, f)
    db.commit()
    return found_full(f)


# ------------------------------------------------------------------ search

def _filters(body: SearchIn) -> matching.Filters:
    return matching.Filters(type=body.type, colours=body.colours, cats=body.cats, blds=body.blds,
                            when_from=body.when_from, when_to=body.when_to, text=body.text)


def _exact_reasons(f: matching.Filters, item: FoundReport) -> list[dict]:
    area = CAT_NAMES.get(place_info(item.place)["cat"], "campus")
    return [{"level": "ok", "text": "Same kind of item"},
            {"level": "ok", "text": f"Same colour: {item.colour}" if f.colours else f"Colour: {item.colour}"},
            {"level": "ok", "text": f"In your places: {area}"},
            {"level": "ok", "text": "Found in your time window"}]


@router.post("/search")
def search(body: SearchIn, user: User = Depends(member), db: DB = Depends(get_db)):
    """Rules only, no AI: instant results while the owner taps the filters."""
    f = _filters(body)
    hits = [i for i in workflow.searchable_found(db, user) if matching.is_exact(f, i)]
    return {"results": [{**found_public(i), "reasons": _exact_reasons(f, i)} for i in hits], "engine": "rules"}


@router.post("/search/ai")
def search_ai(body: SearchIn, user: User = Depends(member), db: DB = Depends(get_db)):
    """"Let AI help": only used when the filters find nothing exact."""
    f = _filters(body)
    pool = [i for i in workflow.searchable_found(db, user) if not matching.is_exact(f, i)]
    if f.type and f.type != "other":
        pool = [i for i in pool if i.type in (f.type, "other")]
    engine, ranked = ai.similar_items(f, pool)
    return {"engine": engine, "results": [{**found_public(r["item"]), "score": r["score"], "reasons": r["reasons"],
                                           "ai_reason": r["ai_reason"]} for r in ranked]}


# ------------------------------------------------------------------ saved searches (lost reports)

def _own_lost(db: DB, user: User, ref: str) -> LostReport:
    l = workflow.lost_by_ref(db, ref)
    if l.owner_id != user.id:
        raise HTTPException(403, "This is not your report.")
    return l


@router.post("/lost")
def save_search(body: LostIn, user: User = Depends(member), db: DB = Depends(get_db)):
    l = workflow.save_lost(db, user, body.model_dump())
    db.commit()
    return lost_json(l)


@router.get("/lost/mine")
def my_lost(user: User = Depends(member), db: DB = Depends(get_db)):
    rows = db.scalars(select(LostReport).where(LostReport.owner_id == user.id).order_by(LostReport.updated.desc()))
    out = []
    for l in rows:
        n = len(workflow.lost_matches(db, l)) if l.status == "active" else 0
        out.append({**lost_json(l), "matches": n})
    return out


@router.get("/lost/{ref}")
def lost_detail(ref: str, user: User = Depends(member), db: DB = Depends(get_db)):
    l = _own_lost(db, user, ref)
    matches = workflow.lost_matches(db, l) if l.status == "active" else []
    case = db.scalar(select(Case).where(Case.lost_id == l.id).order_by(Case.id.desc()))
    fl = matching.lost_filters(l)
    return {"report": lost_json(l), "case": case_json(case, user) if case else None,
            "matches": [{**found_public(i), "reasons": _exact_reasons(fl, i)} for i in matches]}


@router.put("/lost/{ref}")
def edit_search(ref: str, body: LostIn, user: User = Depends(member), db: DB = Depends(get_db)):
    """FR-13: edit a report at any time while it is active."""
    l = _own_lost(db, user, ref)
    if l.status != "active":
        raise HTTPException(409, "This report can no longer be edited.")
    workflow.save_lost(db, user, body.model_dump(), l)
    db.commit()
    return lost_json(l)


@router.post("/lost/{ref}/close")
def close_search(ref: str, user: User = Depends(member), db: DB = Depends(get_db)):
    l = _own_lost(db, user, ref)
    if l.status == "active":
        l.status = "closed"
        db.commit()
    return lost_json(l)
