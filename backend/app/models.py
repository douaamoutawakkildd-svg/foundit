"""Database tables.

Times are stored as integers: milliseconds since 1970 (UTC), like JavaScript's Date.now().
That keeps the frontend and the backend in the same unit and avoids time zone bugs.
"""
import json

from sqlalchemy import Boolean, ForeignKey, Integer, LargeBinary, String, Text, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    first: Mapped[str] = mapped_column(String(60))
    label: Mapped[str] = mapped_column(String(80))
    sub: Mapped[str] = mapped_column(String(120), default="")
    initial: Mapped[str] = mapped_column(String(2))
    role: Mapped[str] = mapped_column(String(20), default="member")   # member | officer


class Session(Base):
    __tablename__ = "sessions"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created: Mapped[int] = mapped_column(BigInteger)
    user: Mapped[User] = relationship()


class Photo(Base):
    __tablename__ = "photos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
    content_type: Mapped[str] = mapped_column(String(40))
    uploader_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created: Mapped[int] = mapped_column(BigInteger)


class FoundReport(Base):
    __tablename__ = "found_reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ref: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    finder_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    photo_id: Mapped[int] = mapped_column(ForeignKey("photos.id"))
    type: Mapped[str] = mapped_column(String(20))
    colour: Mapped[str] = mapped_column(String(20))
    desc: Mapped[str] = mapped_column(String(140))
    place: Mapped[str] = mapped_column(String(80))
    found_at: Mapped[int] = mapped_column(BigInteger)
    # finder_keeps | to_security | at_security
    custody: Mapped[str] = mapped_column(String(20))
    # open | verified | resolved
    status: Mapped[str] = mapped_column(String(20), default="open")
    shelf: Mapped[str] = mapped_column(String(60), default="")
    dropped_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created: Mapped[int] = mapped_column(BigInteger)
    # what the AI suggested, kept to measure how often users correct it
    ai_engine: Mapped[str] = mapped_column(String(20), default="")
    ai_type: Mapped[str] = mapped_column(String(20), default="")
    ai_colour: Mapped[str] = mapped_column(String(20), default="")

    finder: Mapped[User] = relationship()


class LostReport(Base):
    """A saved search: "Notify me when it's found"."""
    __tablename__ = "lost_reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ref: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    type: Mapped[str] = mapped_column(String(20))
    colours_json: Mapped[str] = mapped_column(Text, default="[]")
    cats_json: Mapped[str] = mapped_column(Text, default="[]")
    blds_json: Mapped[str] = mapped_column(Text, default="[]")
    when_key: Mapped[str] = mapped_column(String(20), default="")
    when_from: Mapped[int] = mapped_column(BigInteger)
    when_to: Mapped[int] = mapped_column(BigInteger)
    desc: Mapped[str] = mapped_column(String(140), default="")
    # active | verified | resolved | closed
    status: Mapped[str] = mapped_column(String(20), default="active")
    created: Mapped[int] = mapped_column(BigInteger)
    updated: Mapped[int] = mapped_column(BigInteger)

    @property
    def colours(self) -> list[str]:
        return json.loads(self.colours_json or "[]")

    @property
    def cats(self) -> list[str]:
        return json.loads(self.cats_json or "[]")

    @property
    def blds(self) -> list[str]:
        return json.loads(self.blds_json or "[]")


class Claim(Base):
    """An owner says "This might be mine" about a found item."""
    __tablename__ = "claims"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    found_id: Mapped[int] = mapped_column(ForeignKey("found_reports.id"), index=True)
    lost_id: Mapped[int | None] = mapped_column(ForeignKey("lost_reports.id"), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="filters")   # filters | ai | alert
    # pending | verified | locked | not_mine | closed
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created: Mapped[int] = mapped_column(BigInteger)

    found: Mapped[FoundReport] = relationship()
    attempts: Mapped[list["Attempt"]] = relationship(order_by="Attempt.n", cascade="all, delete-orphan")


class Attempt(Base):
    """One answer to the ownership check. Never edited (NFR-14)."""
    __tablename__ = "attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"))
    n: Mapped[int] = mapped_column(Integer)
    place_answer: Mapped[str] = mapped_column(String(80))
    when_from: Mapped[int] = mapped_column(BigInteger)
    when_to: Mapped[int] = mapped_column(BigInteger)
    place_ok: Mapped[bool] = mapped_column(Boolean)
    time_ok: Mapped[bool] = mapped_column(Boolean)
    passed: Mapped[bool] = mapped_column(Boolean)
    at: Mapped[int] = mapped_column(BigInteger)


class Case(Base):
    """Created when ownership is verified. Ends when the item is collected."""
    __tablename__ = "cases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"))
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    finder_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    found_id: Mapped[int] = mapped_column(ForeignKey("found_reports.id"))
    lost_id: Mapped[int | None] = mapped_column(ForeignKey("lost_reports.id"), nullable=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    path: Mapped[str] = mapped_column(String(20))          # chat | security
    slot_day: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    slot_label: Mapped[str] = mapped_column(String(40), default="")
    plan_place: Mapped[str] = mapped_column(String(80), default="")
    plan_time: Mapped[str] = mapped_column(String(20), default="")
    # verified | awaiting | resolved
    status: Mapped[str] = mapped_column(String(20), default="verified")
    resolved_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    collected_at: Mapped[str] = mapped_column(String(80), default="")
    created: Mapped[int] = mapped_column(BigInteger)

    found: Mapped[FoundReport] = relationship()
    owner: Mapped[User] = relationship(foreign_keys=[owner_id])
    events: Mapped[list["CaseEvent"]] = relationship(order_by="CaseEvent.at", cascade="all, delete-orphan")
    messages: Mapped[list["Message"]] = relationship(order_by="Message.id", cascade="all, delete-orphan")


class CaseEvent(Base):
    """Case timeline (FR-33). Never edited (NFR-14)."""
    __tablename__ = "case_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), index=True)
    text: Mapped[str] = mapped_column(String(120))
    at: Mapped[int] = mapped_column(BigInteger)


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("cases.id"), index=True)
    sender: Mapped[str] = mapped_column(String(10))   # owner | finder | sys
    text: Mapped[str] = mapped_column(String(400))
    at: Mapped[int] = mapped_column(BigInteger)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(String(300))
    icon: Mapped[str] = mapped_column(String(30), default="bell")
    link_view: Mapped[str] = mapped_column(String(20), default="")
    link_param: Mapped[str] = mapped_column(String(40), default="")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    at: Mapped[int] = mapped_column(BigInteger)
