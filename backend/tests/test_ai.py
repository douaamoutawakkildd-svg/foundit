"""AI integration tests. Gemini is replaced by a fake, so the tests stay free and offline."""
from types import SimpleNamespace

import pytest

from app import config
from app.services import ai, matching

from .conftest import jpeg


@pytest.fixture()
def gemini_on(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")


def test_photo_uses_gemini_answer(gemini_on, monkeypatch):
    monkeypatch.setattr(ai, "_gemini", lambda parts: {
        "type": "usb", "colour": "Black", "description": "Black SanDisk USB drive", "has_label": False, "confidence": 93})
    out = ai.analyze_photo(jpeg())
    assert out == {"engine": "gemini", "type": "usb", "colour": "Black", "desc": "Black SanDisk USB drive",
                   "conf": 93, "has_label": False}


def test_photo_ignores_invalid_values(gemini_on, monkeypatch):
    monkeypatch.setattr(ai, "_gemini", lambda parts: {"type": "spaceship", "colour": "Turquoise", "has_label": True})
    out = ai.analyze_photo(jpeg())
    assert out["type"] == "" and out["colour"] == "Black" and out["has_label"] is True


def test_photo_falls_back_when_gemini_fails(gemini_on, monkeypatch):
    def boom(parts):
        raise TimeoutError("slow network")
    monkeypatch.setattr(ai, "_gemini", boom)
    assert ai.analyze_photo(jpeg())["engine"] == "rules"


def test_similar_items_use_gemini_scores(gemini_on, monkeypatch):
    items = [SimpleNamespace(ref="FF-1", type="usb", colour="Grey", desc="Grey USB", place="Cafeteria", found_at=0),
             SimpleNamespace(ref="FF-2", type="usb", colour="Red", desc="Red USB", place="Dorms", found_at=0)]
    monkeypatch.setattr(ai, "_gemini", lambda parts: [{"ref": "FF-1", "score": 88, "reason": "similar colour"},
                                                      {"ref": "FF-404", "score": 99}])
    engine, ranked = ai.similar_items(matching.Filters(type="usb", colours=["Black"]), items)
    assert engine == "gemini"
    assert [r["item"].ref for r in ranked] == ["FF-1"] and ranked[0]["ai_reason"] == "similar colour"
