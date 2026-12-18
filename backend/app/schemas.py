"""Request bodies, validated by Pydantic before any code runs."""
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .catalog import BUILDINGS, CAT_NAMES, COLOUR_NAMES, HANDOVER_PLACES, PLACE_NAMES, TYPE_IDS


class Login(BaseModel):
    user_id: str


class SearchIn(BaseModel):
    type: str | None = None
    colours: list[str] = []
    cats: list[str] = []
    blds: list[str] = []
    when_from: int | None = None
    when_to: int | None = None
    text: str = Field(default="", max_length=140)

    @field_validator("type")
    @classmethod
    def _type(cls, v):
        if v and v not in TYPE_IDS:
            raise ValueError("unknown item type")
        return v or None

    @field_validator("colours")
    @classmethod
    def _colours(cls, v):
        return [c for c in v if c in COLOUR_NAMES]

    @field_validator("cats")
    @classmethod
    def _cats(cls, v):
        return [c for c in v if c in CAT_NAMES]

    @field_validator("blds")
    @classmethod
    def _blds(cls, v):
        return [b for b in v if b in BUILDINGS]


class LostIn(SearchIn):
    """A saved search ("Notify me when it's found")."""
    type: str
    when_key: str = Field(default="", max_length=20)
    when_from: int
    when_to: int
    desc: str = Field(default="", max_length=140)


class FoundIn(BaseModel):
    photo_id: int
    type: str
    colour: str
    desc: str = Field(min_length=2, max_length=120)
    place: str
    found_at: int
    custody: Literal["security", "keep"] = "security"
    # what the AI suggested before the user corrected it (to measure AI accuracy)
    ai_engine: str = Field(default="", max_length=20)
    ai_type: str = Field(default="", max_length=20)
    ai_colour: str = Field(default="", max_length=20)

    @field_validator("type")
    @classmethod
    def _type(cls, v):
        if v not in TYPE_IDS:
            raise ValueError("Choose the item type.")
        return v

    @field_validator("colour")
    @classmethod
    def _colour(cls, v):
        if v not in COLOUR_NAMES:
            raise ValueError("Choose the colour.")
        return v

    @field_validator("place")
    @classmethod
    def _place(cls, v):
        if v not in PLACE_NAMES:
            raise ValueError("Choose where you found it.")
        return v


class ClaimIn(BaseModel):
    found_ref: str
    source: str = "filters"
    lost_ref: str | None = None


class RefIn(BaseModel):
    found_ref: str


class AnswerIn(BaseModel):
    place: str
    when_from: int
    when_to: int


class SlotIn(BaseModel):
    day: int
    label: str = Field(max_length=40)


class PlanIn(BaseModel):
    place: str
    time: str = Field(max_length=20)

    @field_validator("place")
    @classmethod
    def _place(cls, v):
        if v not in HANDOVER_PLACES:
            raise ValueError("Choose a staffed public place from the list.")
        return v


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)


class CodeIn(BaseModel):
    code: str = Field(max_length=20)


class ShelfIn(BaseModel):
    shelf: str = Field(default="", max_length=60)
