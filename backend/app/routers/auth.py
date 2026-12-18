"""Sign in (demo accounts), sign out, current user, and the fixed lists."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session as DB

from .. import catalog, config
from ..database import get_db
from ..models import Session, User
from ..schemas import Login
from ..security import create_session, current_user
from ..serializers import user_json
from ..services import ai

router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/meta")
def meta():
    return {**catalog.meta(), "ai": "gemini" if ai.enabled() else "rules", "demo": config.DEMO_MODE}


@router.get("/auth/accounts")
def accounts(db: DB = Depends(get_db)):
    if not config.DEMO_MODE:
        raise HTTPException(404, "Use AUI single sign-on.")
    return [user_json(u) for u in db.scalars(select(User).order_by(User.role, User.id))]


@router.post("/auth/login")
def login(body: Login, db: DB = Depends(get_db)):
    if not config.DEMO_MODE:
        raise HTTPException(404, "Use AUI single sign-on.")
    user = db.get(User, body.user_id)
    if not user:
        raise HTTPException(404, "Unknown account.")
    token = create_session(db, user)
    db.commit()
    return {"token": token, "user": user_json(user)}


@router.post("/auth/logout")
def logout(user: User = Depends(current_user), db: DB = Depends(get_db)):
    db.execute(delete(Session).where(Session.user_id == user.id))
    db.commit()
    return {"ok": True}


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return user_json(user)
