"""AI integration: Google Gemini (free tier), with a free rule-based fallback.

FoundIt uses AI in only two places (decision from our user testing, see README):
  1. Photo recognition: the finder takes a photo and the AI fills in item type,
     colour and a short description. It also warns when a label or text is visible (FR-17).
  2. Similar items: only when the owner's filters find nothing, the AI ranks found
     items that are *close* (similar colour, nearby place, a day earlier or later).

If GEMINI_API_KEY is not set, or Gemini is slow or fails, the app does not break:
it uses the rules in photos.estimate_colour() and matching.similarity().
"""
import base64
import json
import logging

import httpx

from .. import config
from ..catalog import CAT_NAMES, COLOUR_NAMES, TYPE_IDS, TYPES, place_info
from . import matching
from .photos import estimate_colour
from .timeutil import day_label

log = logging.getLogger("foundit.ai")
API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def enabled() -> bool:
    return bool(config.GEMINI_API_KEY)


def _gemini(parts: list[dict]) -> dict | list:
    """Call Gemini and return the JSON it answered. Raises on any problem."""
    r = httpx.post(
        API.format(model=config.GEMINI_MODEL),
        headers={"x-goog-api-key": config.GEMINI_API_KEY, "Content-Type": "application/json"},
        json={
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        },
        timeout=config.AI_TIMEOUT_SECONDS,
    )
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)


# ------------------------------------------------------------------ 1. photo recognition

PHOTO_PROMPT = """You help a university lost-and-found app. Look at this photo of ONE found item.
Answer in JSON only, with these keys:
"type": one of {types},
"colour": the main colour of the item (not the background), one of {colours},
"description": a short public description, at most 8 words, e.g. "Black and red SanDisk USB drive".
  Never copy names, numbers or private text that is written on the item.
"has_label": true if a name tag, sticker with text, ID, or readable screen is visible, else false,
"confidence": your confidence from 0 to 100 that "type" is right.
Type meanings: {type_help}"""


def analyze_photo(jpeg: bytes) -> dict:
    fallback = {"engine": "rules", "type": "", "colour": estimate_colour(jpeg), "desc": "", "conf": 0,
                "has_label": False}
    fallback["desc"] = f"{fallback['colour']} item"
    if not enabled():
        return fallback
    try:
        prompt = PHOTO_PROMPT.format(
            types=json.dumps(TYPE_IDS), colours=json.dumps(COLOUR_NAMES),
            type_help="; ".join(f"{t[0]} = {t[2]}" for t in TYPES))
        out = _gemini([{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpeg).decode()}},
                       {"text": prompt}])
        t = out.get("type") if out.get("type") in TYPE_IDS else ""
        c = out.get("colour") if out.get("colour") in COLOUR_NAMES else fallback["colour"]
        desc = str(out.get("description") or "").strip()[:120] or f"{c} item"
        conf = max(0, min(100, int(out.get("confidence") or 0))) if t else 0
        return {"engine": "gemini", "type": t, "colour": c, "desc": desc, "conf": conf,
                "has_label": bool(out.get("has_label"))}
    except Exception as e:  # noqa: BLE001 - any failure falls back to the rules
        log.warning("Gemini photo analysis failed, using rules: %s", e)
        return fallback


# ------------------------------------------------------------------ 2. similar items

SIMILAR_PROMPT = """You help a university lost-and-found app. An owner lost an item. Their filters found
no exact match, so rate how likely each found item below is the owner's item, from 0 to 100.
People often get the colour slightly wrong, mix up nearby buildings, or the day by one.
Owner's search: {owner}
Found items: {items}
Answer in JSON only: a list of objects {{"ref": "...", "score": 0-100, "reason": "max 12 words"}}.
Only include items with score 50 or more."""


def similar_items(f: matching.Filters, candidates: list) -> tuple[str, list[dict]]:
    """Return (engine, [{"item", "score", "reasons", "ai_reason"}]) sorted by score."""
    rule = {c.ref: matching.similarity(f, c) for c in candidates}
    results = {c.ref: {"item": c, "score": rule[c.ref]["score"], "reasons": rule[c.ref]["reasons"],
                       "ai_reason": ""} for c in candidates}
    engine = "rules"
    if enabled() and candidates:
        try:
            owner = {"type": f.type, "colours": f.colours, "areas": [CAT_NAMES.get(c, c) for c in f.cats],
                     "buildings": f.blds, "text": f.text,
                     "lost_between": [day_label(f.when_from), day_label(f.when_to)] if f.when_from else None}
            items = [{"ref": c.ref, "type": c.type, "colour": c.colour, "description": c.desc,
                      "area": CAT_NAMES.get(place_info(c.place)["cat"]), "place": c.place,
                      "found": day_label(c.found_at)} for c in candidates[:40]]
            out = _gemini([{"text": SIMILAR_PROMPT.format(owner=json.dumps(owner), items=json.dumps(items))}])
            seen = set()
            for row in out if isinstance(out, list) else []:
                ref = row.get("ref")
                if ref in results:
                    results[ref]["score"] = max(0, min(97, int(row.get("score") or 0)))
                    results[ref]["ai_reason"] = str(row.get("reason") or "")[:120]
                    seen.add(ref)
            for ref in results:            # items Gemini left out are not close
                if ref not in seen:
                    results[ref]["score"] = min(results[ref]["score"], 40)
            engine = "gemini"
        except Exception as e:  # noqa: BLE001
            log.warning("Gemini similar items failed, using rules: %s", e)
    ranked = sorted((r for r in results.values() if r["score"] >= 55), key=lambda r: -r["score"])
    return engine, ranked[:6]
