"""Home screen ("Needs your attention") and in-app notifications (FR-20)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session as DB

from ..catalog import type_noun
from ..database import get_db
from ..models import Case, Claim, FoundReport, LostReport, Notification, User
from ..security import current_user, member
from ..services import workflow
from ..services.timeutil import day_label

router = APIRouter(prefix="/api", tags=["home"])


@router.get("/home")
def home(user: User = Depends(member), db: DB = Depends(get_db)):
    items = []
    for c in db.scalars(select(Case).where(Case.owner_id == user.id, Case.status != "resolved")):
        noun = type_noun(c.found.type)
        if c.path == "chat":
            sub = "Plan the handover in the private chat"
        elif c.slot_day:
            sub = f"Pickup booked: {day_label(c.slot_day)}, {c.slot_label}"
        else:
            sub = "Choose a pickup time at the Security Office"
        items.append({"icon": "ticket", "cls": "v", "title": f"Pickup code {c.code} · your {noun}", "sub": sub,
                      "view": "case", "param": c.id})
    for cl in db.scalars(select(Claim).where(Claim.owner_id == user.id, Claim.status == "pending")):
        if cl.found.status == "open":
            items.append({"icon": "shield-question", "cls": "c", "title": f"Finish the check for the {cl.found.desc}",
                          "sub": "Two quick questions: where and when", "view": "prove", "param": cl.id,
                          "pill": "Action"})
    for l in db.scalars(select(LostReport).where(LostReport.owner_id == user.id, LostReport.status == "active")):
        n = len(workflow.lost_matches(db, l))
        noun = type_noun(l.type)
        if n:
            items.append({"icon": "sparkles", "cls": "c", "title": f"New match for your {noun}",
                          "sub": "Review it privately", "view": "lost", "param": l.ref, "pill": "New"})
        else:
            items.append({"icon": "radar", "cls": "s", "title": f"Watching for your {noun}",
                          "sub": f"Saved search {l.ref} · we'll notify you", "view": "lost", "param": l.ref})
    for c in db.scalars(select(Case).where(Case.finder_id == user.id, Case.status != "resolved")):
        f = c.found
        sub = "Open the private chat to plan the handover" if c.path == "chat" else (
            "Safe at the Security Office" if f.custody == "at_security" else "Drop the item at the Security Office")
        items.append({"icon": "hand-heart", "cls": "m", "title": "Owner found", "sub": sub, "view": "fcase",
                      "param": f.ref, "pill": "Action" if f.custody != "at_security" else None})
    counts = {
        "lost": db.query(LostReport).filter(LostReport.owner_id == user.id).count(),
        "found": db.query(FoundReport).filter(FoundReport.finder_id == user.id).count(),
    }
    return {"attention": items, "counts": counts}


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: DB = Depends(get_db)):
    rows = list(db.scalars(select(Notification).where(Notification.user_id == user.id)
                           .order_by(Notification.at.desc(), Notification.id.desc()).limit(60)))
    return {"unread": sum(1 for n in rows if not n.read),
            "items": [{"id": n.id, "title": n.title, "body": n.body, "icon": n.icon, "view": n.link_view,
                       "param": n.link_param, "read": n.read, "at": n.at} for n in rows]}


@router.post("/notifications/{nid}/read")
def read_one(nid: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    n = db.get(Notification, nid)
    if not n or n.user_id != user.id:
        raise HTTPException(404, "Notification not found.")
    n.read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def read_all(user: User = Depends(current_user), db: DB = Depends(get_db)):
    db.execute(update(Notification).where(Notification.user_id == user.id).values(read=True))
    db.commit()
    return {"ok": True}
