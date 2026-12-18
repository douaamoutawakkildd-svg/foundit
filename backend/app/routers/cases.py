"""Cases: pickup code, pickup slot, private chat and handover."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DB

from ..database import get_db
from ..models import Case, Message, User
from ..schemas import CodeIn, MessageIn, PlanIn, SlotIn
from ..security import current_user
from ..serializers import case_json
from ..services import privacy, workflow
from ..services.timeutil import now_ms

router = APIRouter(prefix="/api/cases", tags=["cases"])


def _case(db: DB, user: User, case_id: int, roles=("owner", "finder", "officer")) -> Case:
    c = db.get(Case, case_id)
    if not c:
        raise HTTPException(404, "Case not found.")
    role = "owner" if user.id == c.owner_id else "officer" if user.role == "officer" else \
        "finder" if user.id == c.finder_id else None
    if role not in roles:
        raise HTTPException(403, "You are not part of this case.")
    return c


@router.get("/{case_id}")
def get(case_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return case_json(_case(db, user, case_id), user)


@router.post("/{case_id}/slot")
def book_slot(case_id: int, body: SlotIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    c = _case(db, user, case_id, ("owner",))
    if c.path != "security" or c.status == "resolved":
        raise HTTPException(409, "No pickup to book for this case.")
    workflow.book_slot(db, c, body.day, body.label)
    db.commit()
    return case_json(c, user)


@router.delete("/{case_id}/slot")
def clear_slot(case_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    c = _case(db, user, case_id, ("owner",))
    c.slot_day, c.slot_label = None, ""
    db.commit()
    return case_json(c, user)


# ------------------------------------------------------------------ private chat (FR-30, FR-31, FR-35)

def _messages(c: Case, role: str) -> dict:
    out = [{"from": "sys" if m.sender == "sys" else ("me" if m.sender == role else "them"),
            "text": m.text, "at": m.at} for m in c.messages]
    return {"messages": out, "closed": workflow.chat_closed(c), "plan": case_json(c, c.owner)["plan"]}


@router.get("/{case_id}/messages")
def read_messages(case_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    c = _case(db, user, case_id, ("owner", "finder"))     # the Security Office cannot read the chat
    return _messages(c, "owner" if user.id == c.owner_id else "finder")


def _post(db: DB, c: Case, role: str, text: str) -> bool:
    masked, hidden = privacy.mask(text.strip())
    t = now_ms()
    db.add(Message(case_id=c.id, sender=role, text=masked, at=t))
    if hidden:
        db.add(Message(case_id=c.id, sender="sys",
                       text="Phone numbers, emails and social handles are hidden to protect both of you.", at=t))
    return hidden


@router.post("/{case_id}/messages")
def send_message(case_id: int, body: MessageIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    c = _case(db, user, case_id, ("owner", "finder"))
    if workflow.chat_closed(c):
        raise HTTPException(410, "This chat is closed.")
    role = "owner" if user.id == c.owner_id else "finder"
    first = not any(m.sender == role for m in c.messages)
    _post(db, c, role, body.text)
    if first:
        other = c.finder_id if role == "owner" else c.owner_id
        workflow.notify(db, other, "New private message",
                        "The owner wrote to you." if role == "owner" else "The finder wrote to you.",
                        "message-circle", "chat", c.id)
    db.commit()
    db.refresh(c)
    return _messages(c, role)


@router.post("/{case_id}/plan")
def set_plan(case_id: int, body: PlanIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    c = _case(db, user, case_id, ("owner", "finder"))
    if c.status == "resolved":
        raise HTTPException(409, "This case is resolved.")
    role = "owner" if user.id == c.owner_id else "finder"
    c.plan_place, c.plan_time = body.place, body.time
    _post(db, c, role, f"Handover plan: {body.place} at {body.time}.")
    db.commit()
    db.refresh(c)
    return _messages(c, role)


@router.post("/{case_id}/collected")
def owner_collected(case_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """The owner confirms they got the item back (chat path)."""
    c = _case(db, user, case_id, ("owner",))
    workflow.resolve_case(db, c, c.plan_place or "the handover place")
    db.commit()
    return case_json(c, user)


@router.post("/{case_id}/handover")
def finder_handover(case_id: int, body: CodeIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    """The finder types the owner's pickup code at the handover."""
    c = _case(db, user, case_id, ("finder",))
    if not workflow.check_code(c, body.code):
        raise HTTPException(400, "That code doesn't match. Check it with the owner.")
    workflow.resolve_case(db, c, c.plan_place or "the handover place")
    db.commit()
    return case_json(c, user)
