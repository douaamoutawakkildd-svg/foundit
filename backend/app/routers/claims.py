"""Claims: "This might be mine", "Not mine", and the ownership check (where + when)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from .. import config
from ..database import get_db
from ..models import Case, Claim, User
from ..schemas import AnswerIn, ClaimIn, RefIn
from ..security import member
from ..serializers import found_public
from ..services import workflow

router = APIRouter(prefix="/api", tags=["claims"])


def claim_json(db: DB, c: Claim) -> dict:
    case = db.scalar(select(Case).where(Case.claim_id == c.id))
    return {
        "id": c.id, "status": c.status, "source": c.source,
        "item": found_public(c.found),
        # only pass/fail per attempt: never which part was wrong (FR-27)
        "attempts": [{"n": a.n, "passed": a.passed, "at": a.at} for a in c.attempts],
        "attempts_left": max(0, config.MAX_ATTEMPTS - len(c.attempts)) if c.status == "pending" else 0,
        "max_attempts": config.MAX_ATTEMPTS,
        "case_id": case.id if case else None,
    }


def _own_claim(db: DB, user: User, claim_id: int) -> Claim:
    c = db.get(Claim, claim_id)
    if not c or c.owner_id != user.id:
        raise HTTPException(404, "Check not found.")
    return c


@router.post("/claims")
def start(body: ClaimIn, user: User = Depends(member), db: DB = Depends(get_db)):
    c = workflow.start_claim(db, user, body.found_ref, body.source, body.lost_ref)
    db.commit()
    return claim_json(db, c)


@router.get("/claims/{claim_id}")
def get(claim_id: int, user: User = Depends(member), db: DB = Depends(get_db)):
    return claim_json(db, _own_claim(db, user, claim_id))


@router.post("/claims/{claim_id}/answer")
def answer(claim_id: int, body: AnswerIn, user: User = Depends(member), db: DB = Depends(get_db)):
    c = _own_claim(db, user, claim_id)
    try:
        result = workflow.answer_claim(db, user, c, body.place, body.when_from, body.when_to)
    except HTTPException:
        db.commit()   # keep a "closed" status if the item was taken meanwhile
        raise
    db.commit()
    return {**result, "claim": claim_json(db, c)}


@router.post("/not-mine")
def not_mine(body: RefIn, user: User = Depends(member), db: DB = Depends(get_db)):
    workflow.not_mine(db, user, body.found_ref)
    db.commit()
    return {"ok": True}
