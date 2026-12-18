"""Unit tests for the rules: matching, ownership check, privacy, photos."""
from types import SimpleNamespace

import pytest

from app.services import matching, ownership, photos, privacy
from app.services.timeutil import HOUR

from .conftest import jpeg

T = 1_800_000_000_000  # a fixed time


def item(**kw):
    base = dict(type="usb", colour="Black", place="Engineering Building · Lecture Hall A", found_at=T, desc="Black USB")
    base.update(kw)
    return SimpleNamespace(**base)


def test_exact_match_needs_all_four_filters():
    f = matching.Filters(type="usb", colours=["Black"], cats=["class"], when_from=T - 2 * HOUR, when_to=T)
    assert matching.is_exact(f, item())
    assert not matching.is_exact(f, item(type="phone"))
    assert not matching.is_exact(f, item(colour="Red"))
    assert not matching.is_exact(f, item(place="Cafeteria"))
    assert not matching.is_exact(f, item(found_at=T - 10 * HOUR))


def test_building_filter_for_classrooms():
    f = matching.Filters(type="usb", cats=["class"], blds=["NAB"])
    assert not matching.is_exact(f, item())
    assert matching.is_exact(f, item(place="NAB · Classrooms"))


def test_i_dont_know_place_matches_everywhere():
    assert matching.is_exact(matching.Filters(type="usb", cats=["unknown"]), item(place="Parking"))


def test_similarity_prefers_close_items():
    f = matching.Filters(type="usb", colours=["Black"], cats=["class"], when_from=T - HOUR, when_to=T)
    near = matching.similarity(f, item(colour="Grey"))
    far = matching.similarity(f, item(colour="Green", place="Dorms", found_at=T + 9 * 24 * HOUR))
    assert near["score"] > far["score"]
    assert any(r["level"] == "near" for r in near["reasons"])


def test_ownership_check_where_and_when():
    found = item()
    assert ownership.check(found, "Engineering Building · Lecture Hall A", T - 3 * HOUR, T + HOUR) == (True, True)
    # same building, other room: accepted
    assert ownership.check(found, "Engineering Building · Lecture Hall B", T - 3 * HOUR, T)[0]
    # wrong place, wrong day
    assert ownership.check(found, "Cafeteria", T - 50 * HOUR, T - 44 * HOUR) == (False, False)


def test_ownership_check_refuses_vague_answers():
    with pytest.raises(ownership.InvalidAnswer):
        ownership.check(item(), "Cafeteria", T - 48 * HOUR, T)      # a 2-day window is not an answer
    with pytest.raises(ownership.InvalidAnswer):
        ownership.check(item(), "Somewhere", T - HOUR, T)


@pytest.mark.parametrize("text", ["call me 06 12 34 56 78", "mail karim@aui.ma", "insta @karim_92",
                                  "+212 612-345-678"])
def test_chat_hides_contact_details(text):
    masked, hidden = privacy.mask(text)
    assert hidden and privacy.HIDDEN in masked


def test_chat_keeps_normal_text():
    masked, hidden = privacy.mask("See you at 4:20 PM in Building 9, room 105")
    assert not hidden and masked.startswith("See you")


def test_photo_is_compressed_and_colour_guessed():
    big = jpeg(size=(4000, 3000))
    small = photos.compress(big)
    assert len(small) <= 1024 * 1024
    assert photos.estimate_colour(small) == "Black"


def test_bad_file_is_refused():
    with pytest.raises(photos.BadPhoto):
        photos.compress(b"not an image")
