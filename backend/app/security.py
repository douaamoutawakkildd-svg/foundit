"""Authentication.

The real FoundIt must use AUI single sign-on (NFR-12) and never store passwords.
We have no access to AUI SSO for this project, so DEMO_MODE offers demo accounts:
signing in creates a random session token, sent as "Authorization: Bearer <token>".
"""
import secrets

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session as DB

from .database import get_db
from .models import Session, User
from .services.timeutil import now_ms


def create_session(db: DB, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(Session(token=token, user_id=user.id, created=now_ms()))
    return token


def current_user(authorization: str = Header(default=""), db: DB = Depends(get_db)) -> User:
    token = authorization.removeprefix("Bearer ").strip()
    s = db.get(Session, token) if token else None
    if not s:
        raise HTTPException(401, "Please sign in.")
    return s.user


def member(user: User = Depends(current_user)) -> User:
    """Students and staff (owners and finders)."""
    if user.role == "officer":
        raise HTTPException(403, "The Security Office account cannot do this.")
    return user


def officer(user: User = Depends(current_user)) -> User:
    if user.role != "officer":
        raise HTTPException(403, "Only the Security Office can do this.")
    return user
