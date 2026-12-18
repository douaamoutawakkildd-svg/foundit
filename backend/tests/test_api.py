"""End-to-end API tests: the scenarios from our requirements document."""
import json

from app import config
from app.services.timeutil import HOUR, now_ms

from .conftest import jpeg, login

USB_PLACE = "Engineering Building · Lecture Hall B"


def report_found(client, who="salma", custody="keep", place=USB_PLACE, colour="Black", minutes_ago=30):
    h = login(client, who)
    photo = client.post("/api/photos", files={"file": ("usb.jpg", jpeg(), "image/jpeg")},
                        data={"analyze": "true"}, headers=h).json()
    assert photo["ai"]["engine"] == "rules" and photo["ai"]["colour"] == "Black"
    r = client.post("/api/found", headers=h, json={
        "photo_id": photo["id"], "type": "usb", "colour": colour, "desc": "Black USB drive with a blue tab",
        "place": place, "found_at": now_ms() - minutes_ago * 60_000, "custody": custody})
    assert r.status_code == 200, r.text
    return h, r.json()


def karim_answers(client, h, claim_id, place=USB_PLACE, ok_time=True):
    t = now_ms() - 2 * HOUR if ok_time else now_ms() - 60 * HOUR
    return client.post(f"/api/claims/{claim_id}/answer", headers=h,
                       json={"place": place, "when_from": t, "when_to": t + 3 * HOUR}).json()


def test_scenario_karim_usb_chat_path(client):
    """P3: Karim loses his USB drive, a student finds it and keeps it."""
    salma, found = report_found(client)
    karim = login(client, "karim")

    # 1. Karim filters: item, colour, place, time. The result hides the exact place and time.
    res = client.post("/api/search", headers=karim, json={
        "type": "usb", "colours": ["Black"], "cats": ["class"], "when_from": now_ms() - 3 * HOUR,
        "when_to": now_ms()}).json()["results"]
    hit = next(r for r in res if r["ref"] == found["ref"])
    assert "place" not in hit and "found_at" not in hit and "finder" not in json.dumps(hit)
    assert hit["area"] == "Classrooms & lecture halls"

    # 2. "This might be mine" -> one wrong answer, then the right one.
    claim = client.post("/api/claims", headers=karim, json={"found_ref": found["ref"]}).json()
    wrong = karim_answers(client, karim, claim["id"], place="Cafeteria")
    assert wrong == {**wrong, "passed": False, "attempts_left": 1, "locked": False}
    assert "Engineering" not in json.dumps(wrong)          # FR-27: the answer is never revealed
    ok = karim_answers(client, karim, claim["id"])
    assert ok["passed"] and ok["case_id"]

    # 3. The owner gets a pickup code; the finder never sees it.
    case_id = ok["case_id"]
    owner_view = client.get(f"/api/cases/{case_id}", headers=karim).json()
    finder_view = client.get(f"/api/cases/{case_id}", headers=salma).json()
    assert owner_view["path"] == "chat" and owner_view["code"].startswith("FI-")
    assert "code" not in finder_view and finder_view["other"] == "Owner"
    assert owner_view["other"] == "Anonymous finder"

    # 4. Private chat hides phone numbers.
    msgs = client.post(f"/api/cases/{case_id}/messages", headers=karim,
                       json={"text": "Hi! my number is 06 12 34 56 78"}).json()["messages"]
    assert "06 12" not in json.dumps(msgs) and msgs[-1]["from"] == "sys"
    assert client.get(f"/api/cases/{case_id}/messages", headers=salma).json()["messages"][0]["from"] == "them"
    officer = login(client, "amine")
    assert client.get(f"/api/cases/{case_id}/messages", headers=officer).status_code == 403

    # 5. Handover: the finder types the owner's code.
    assert client.post(f"/api/cases/{case_id}/handover", headers=salma, json={"code": "FI-0000"}).status_code == 400
    done = client.post(f"/api/cases/{case_id}/handover", headers=salma, json={"code": owner_view["code"]}).json()
    assert done["status"] == "resolved"
    assert [e["text"] for e in done["events"]][-2:] == ["Collection confirmed", "Case resolved"]

    # 6. The chat closes 24 hours after the case is resolved (FR-35).
    config.CHAT_CLOSE_AFTER_MS = -1
    try:
        assert client.post(f"/api/cases/{case_id}/messages", headers=karim, json={"text": "thanks"}).status_code == 410
    finally:
        config.CHAT_CLOSE_AFTER_MS = 24 * 3600 * 1000


def test_scenario_kenza_security_office_path(client):
    """P2: the finder drops the item at the Security Office; the owner collects it with the code."""
    _, found = report_found(client, custody="security")
    karim, officer = login(client, "karim"), login(client, "amine")
    claim = client.post("/api/claims", headers=karim, json={"found_ref": found["ref"]}).json()
    case_id = karim_answers(client, karim, claim["id"])["case_id"]
    case = client.get(f"/api/cases/{case_id}", headers=karim).json()
    assert case["path"] == "security"

    # Not at the office yet: the officer cannot release it.
    assert client.post(f"/api/officer/release/{case_id}", headers=officer, json={"code": case["code"]}).status_code == 409
    client.post(f"/api/officer/receive/{found['ref']}", headers=officer)
    client.post(f"/api/cases/{case_id}/slot", headers=karim, json={"day": now_ms(), "label": "2:00 PM – 4:00 PM"})

    hit = client.get("/api/officer/lookup", params={"q": case["code"].replace("-", " ").lower()}, headers=officer).json()
    assert hit["hits"][0]["case"]["owner_initial"] == "K."                    # only the initial
    assert client.post(f"/api/officer/release/{case_id}", headers=officer, json={"code": "FI-1"}).status_code == 400
    released = client.post(f"/api/officer/release/{case_id}", headers=officer, json={"code": case["code"]}).json()
    assert released["status"] == "resolved"
    titles = [n["title"] for n in client.get("/api/notifications", headers=karim).json()["items"]]
    assert any("Case resolved" in t for t in titles)


def test_two_wrong_answers_lock_the_claim(client):
    _, found = report_found(client)
    yasmine = login(client, "yasmine")
    claim = client.post("/api/claims", headers=yasmine, json={"found_ref": found["ref"]}).json()
    karim_answers(client, yasmine, claim["id"], place="Cafeteria")
    second = karim_answers(client, yasmine, claim["id"], place="Cafeteria", ok_time=False)
    assert second["locked"] and second["attempts_left"] == 0
    # The item disappears from her results and she cannot try again.
    res = client.post("/api/search", headers=yasmine, json={"type": "usb"}).json()["results"]
    assert found["ref"] not in [r["ref"] for r in res]
    assert client.post(f"/api/claims/{claim['id']}/answer", headers=yasmine,
                       json={"place": USB_PLACE, "when_from": now_ms() - HOUR, "when_to": now_ms()}).status_code == 409


def test_saved_search_notifies_owner(client):
    """FR-20: "Notify me when it's found"."""
    karim = login(client, "karim")
    saved = client.post("/api/lost", headers=karim, json={
        "type": "usb", "colours": ["Black"], "cats": ["class"], "blds": ["Engineering"],
        "when_key": "today", "when_from": now_ms() - 5 * HOUR, "when_to": now_ms()}).json()
    assert saved["ref"].startswith("LF-") and saved["status"] == "active"
    _, found = report_found(client)
    notes = client.get("/api/notifications", headers=karim).json()
    assert notes["unread"] >= 1 and "New match" in notes["items"][0]["title"]
    detail = client.get(f"/api/lost/{saved['ref']}", headers=karim).json()
    assert found["ref"] in [m["ref"] for m in detail["matches"]]
    # Edit and close (FR-13)
    client.post(f"/api/lost/{saved['ref']}/close", headers=karim)
    assert client.get(f"/api/lost/{saved['ref']}", headers=karim).json()["report"]["status"] == "closed"


def test_not_mine_hides_item(client):
    _, found = report_found(client)
    karim = login(client, "karim")
    client.post("/api/not-mine", headers=karim, json={"found_ref": found["ref"]})
    res = client.post("/api/search", headers=karim, json={"type": "usb"}).json()["results"]
    assert found["ref"] not in [r["ref"] for r in res]


def test_ai_help_uses_free_fallback_without_key(client):
    karim = login(client, "karim")
    out = client.post("/api/search/ai", headers=karim, json={
        "type": "usb", "colours": ["Black"], "cats": ["class"], "when_from": now_ms() - 3 * HOUR,
        "when_to": now_ms()}).json()
    assert out["engine"] == "rules"
    assert all(55 <= r["score"] <= 97 for r in out["results"])


def test_roles_are_enforced(client):
    karim = login(client, "karim")
    assert client.get("/api/officer/custody", headers=karim).status_code == 403
    assert client.get("/api/home").status_code == 401
    _, found = report_found(client)
    assert client.get(f"/api/found/{found['ref']}", headers=karim).status_code == 403
    salma = login(client, "salma")
    assert client.post("/api/claims", headers=salma, json={"found_ref": found["ref"]}).status_code == 400
