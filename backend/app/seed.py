"""Demo data: accounts and found items, so the app can be tried right away.

Times are relative to "now", so the demo always looks fresh. Illustrations are the
drawings from our prototype; the USB drive is a real photo taken by our team.
"""
from pathlib import Path

from sqlalchemy.orm import Session as DB

from .database import Base, engine
from .models import Case, CaseEvent, Claim, FoundReport, LostReport, Photo, User
from .services.timeutil import DAY, HOUR, MIN, day_start, now_ms

ASSETS = Path(__file__).parent / "seed_assets"

USERS = [
    ("karim", "Karim", "Prof. Karim", "Faculty · School of Science & Engineering", "K", "member"),
    ("salma", "Salma", "Salma", "Student · Computer Science", "S", "member"),
    ("yasmine", "Yasmine", "Yasmine", "Student · Business Administration", "Y", "member"),
    ("amine", "Amine", "Officer Amine", "Security Office · Building 9", "A", "officer"),
]


def _scene(bg1: str, bg2: str, inner: str, w: int = 400, h: int = 300) -> bytes:
    waves = "".join(f'<path d="M0 {y} C 120 {y - 10}, 260 {y + 12}, {w} {y}" fill="none"/>' for y in (40, 95, 150, 205, 260))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>'
            f'<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg1}"/>'
            f'<stop offset="1" stop-color="{bg2}"/></linearGradient><radialGradient id="l" cx=".3" cy=".2" r=".9">'
            f'<stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
            f'</radialGradient></defs><rect width="{w}" height="{h}" fill="url(#g)"/><g opacity=".12" stroke="#000">{waves}'
            f'</g>{inner}<rect width="{w}" height="{h}" fill="url(#l)"/></svg>').encode()


DESK, TABLE, GRASS = ("#C99A6B", "#9C6B40"), ("#D9DCE3", "#AEB4C2"), ("#8DBF6A", "#4F8A3C")
ART = {
    "usbGrey": lambda: _scene(*TABLE, '<ellipse cx="200" cy="205" rx="110" ry="14" fill="#000" opacity=".2"/><g transform="rotate(8 200 160)"><rect x="100" y="140" width="46" height="36" rx="4" fill="#d9dde3" stroke="#9aa1ad" stroke-width="2"/><rect x="144" y="128" width="160" height="60" rx="14" fill="#8a8f99"/><circle cx="286" cy="158" r="10" fill="none" stroke="#5f646d" stroke-width="5"/><path d="M296 158 q40 -30 60 10 q-20 40 -60 0" fill="none" stroke="#b9a24a" stroke-width="6"/></g>'),
    "charger": lambda: _scene(*TABLE, '<ellipse cx="190" cy="215" rx="120" ry="14" fill="#000" opacity=".2"/><rect x="110" y="120" width="140" height="84" rx="16" fill="#f4f4f4" stroke="#c8ccd4" stroke-width="3"/><circle cx="180" cy="162" r="14" fill="#e3e6ea"/><path d="M250 165 C 320 160, 300 240, 360 230" fill="none" stroke="#f4f4f4" stroke-width="9" stroke-linecap="round"/><path d="M110 150 C 60 140, 70 90, 30 80" fill="none" stroke="#f4f4f4" stroke-width="9" stroke-linecap="round"/>'),
    "headphones": lambda: _scene(*DESK, '<ellipse cx="200" cy="230" rx="120" ry="14" fill="#000" opacity=".25"/><path d="M110 190 C 110 80, 290 80, 290 190" fill="none" stroke="#22232b" stroke-width="18" stroke-linecap="round"/><rect x="82" y="160" width="56" height="78" rx="24" fill="#22232b"/><rect x="262" y="160" width="56" height="78" rx="24" fill="#22232b"/><rect x="92" y="172" width="36" height="54" rx="16" fill="#3a3c48"/><rect x="272" y="172" width="36" height="54" rx="16" fill="#3a3c48"/>'),
    "key": lambda: _scene(*GRASS, '<ellipse cx="200" cy="200" rx="100" ry="12" fill="#000" opacity=".25"/><circle cx="140" cy="160" r="38" fill="none" stroke="#d9b54a" stroke-width="16"/><rect x="172" y="152" width="150" height="18" rx="6" fill="#d9b54a"/><rect x="280" y="168" width="12" height="22" fill="#d9b54a"/><rect x="300" y="168" width="12" height="16" fill="#d9b54a"/>'),
    "keysLanyard": lambda: _scene(*TABLE, '<path d="M60 40 C 120 160, 220 120, 200 150" fill="none" stroke="#d83a3a" stroke-width="14"/><circle cx="205" cy="160" r="16" fill="none" stroke="#b8bcc4" stroke-width="5"/><g fill="#c7cbd3"><rect x="200" y="172" width="16" height="90" rx="5"/><rect x="216" y="236" width="14" height="10"/><g transform="rotate(30 210 170)"><rect x="210" y="172" width="16" height="80" rx="5"/></g></g>'),
    "glassesCase": lambda: _scene(*TABLE, '<ellipse cx="200" cy="215" rx="130" ry="14" fill="#000" opacity=".2"/><rect x="80" y="120" width="240" height="90" rx="45" fill="#2b2f52"/><path d="M84 165 H316" stroke="#4c517d" stroke-width="4"/>'),
    "bottle": lambda: _scene(*TABLE, '<ellipse cx="200" cy="262" rx="70" ry="10" fill="#000" opacity=".2"/><rect x="168" y="44" width="64" height="30" rx="8" fill="#1d1d22"/><rect x="150" y="70" width="100" height="190" rx="30" fill="#2f9a5a"/><rect x="164" y="120" width="30" height="30" rx="6" fill="#ffd166" transform="rotate(-10 179 135)"/><circle cx="218" cy="190" r="14" fill="#ff6b6b"/>'),
    "wallet": lambda: _scene(*TABLE, '<ellipse cx="200" cy="225" rx="120" ry="14" fill="#000" opacity=".2"/><rect x="96" y="100" width="210" height="130" rx="16" fill="#3a2418"/><path d="M96 150 H306" stroke="#5a3a28" stroke-width="4"/><rect x="250" y="140" width="56" height="30" rx="8" fill="#5a3a28"/>'),
    "earbuds": lambda: _scene(*DESK, '<ellipse cx="200" cy="215" rx="90" ry="12" fill="#000" opacity=".25"/><rect x="130" y="110" width="140" height="100" rx="40" fill="#f8f8f8" stroke="#d6d9de" stroke-width="3"/><path d="M130 150 H270" stroke="#d6d9de" stroke-width="3"/><circle cx="200" cy="175" r="4" fill="#9adf9a"/>'),
    "phonePink": lambda: _scene(*TABLE, '<ellipse cx="200" cy="262" rx="90" ry="12" fill="#000" opacity=".2"/><rect x="130" y="30" width="140" height="232" rx="24" fill="#ef8fbf"/><circle cx="168" cy="70" r="16" fill="#2a2a2a"/><circle cx="168" cy="108" r="16" fill="#2a2a2a"/>'),
}

# finder, art, type, colour, description, place, minutes ago, custody, shelf
FOUND = [
    ("salma", "usb_real.jpg", "usb", "Black", "Black and red SanDisk USB drive", "Engineering Building · Lecture Hall A", 55, "finder_keeps", ""),
    ("yasmine", "usbGrey", "usb", "Grey", "Grey USB drive with a keyring", "Building 4 · Classrooms", 120, "finder_keeps", ""),
    ("yasmine", "charger", "charger", "White", "White laptop charger with a long cable", "Library · Upper floor", 300, "finder_keeps", ""),
    ("salma", "headphones", "audio", "Black", "Black over-ear headphones", "Library · Ground floor", 26 * 60, "to_security", ""),
    ("salma", "key", "keys", "Gold", "Single gold room key", "Main gate", 30 * 60, "finder_keeps", ""),
    ("yasmine", "glassesCase", "glasses", "Blue", "Dark blue glasses case", "NAB · Classrooms", 50 * 60, "finder_keeps", ""),
    ("salma", "bottle", "bottle", "Green", "Green metal water bottle with stickers", "Cafeteria", 180, "finder_keeps", ""),
    ("amine", "wallet", "wallet", "Brown", "Dark brown leather wallet", "Student center", 2 * 24 * 60, "at_security", "Shelf B · Box 2"),
    ("amine", "keysLanyard", "keys", "Silver", "Silver keys on a red lanyard", "Sports complex", 22 * 60, "at_security", "Shelf A · Box 5"),
    ("amine", "phonePink", "phone", "Pink", "Pink phone with two camera lenses", "Coffee shop", 4 * 60, "at_security", "Shelf A · Box 1"),
]


def _photo(db: DB, art: str, t: int) -> Photo:
    if art.endswith(".jpg"):
        p = Photo(data=(ASSETS / art).read_bytes(), content_type="image/jpeg", created=t)
    else:
        p = Photo(data=ART[art](), content_type="image/svg+xml", created=t)
    db.add(p)
    db.flush()
    return p


def seed(db: DB):
    n = now_ms()
    for u in USERS:
        db.add(User(id=u[0], first=u[1], label=u[2], sub=u[3], initial=u[4], role=u[5]))
    db.flush()
    for i, (finder, art, typ, colour, desc, place, mins, custody, shelf) in enumerate(FOUND):
        found_at = (n - mins * MIN) // MIN * MIN
        f = FoundReport(ref=f"FF-{7313 - i * 3}", finder_id=finder, photo_id=_photo(db, art, found_at).id, type=typ,
                        colour=colour, desc=desc, place=place, found_at=found_at, custody=custody, status="open",
                        shelf=shelf, created=found_at + 4 * MIN,
                        dropped_at=found_at + 40 * MIN if custody == "at_security" else None)
        db.add(f)

    # one resolved case, for the Security Office history
    t0 = n - 6 * DAY
    f = FoundReport(ref="FF-7270", finder_id="amine", photo_id=_photo(db, "earbuds", t0).id, type="audio",
                    colour="White", desc="White wireless earbuds case", place="Coffee shop", found_at=t0,
                    custody="at_security", status="resolved", shelf="Released", created=t0, dropped_at=t0 + HOUR)
    db.add(f)
    db.flush()
    lost = LostReport(ref="LF-2031", owner_id="yasmine", type="audio", colours_json='["White"]', cats_json='["food"]',
                      when_key="range", when_from=t0 - 2 * HOUR, when_to=t0, status="resolved", created=t0,
                      updated=t0 + DAY)
    db.add(lost)
    db.flush()
    claim = Claim(owner_id="yasmine", found_id=f.id, lost_id=lost.id, source="alert", status="verified",
                  created=t0 + 2 * HOUR)
    db.add(claim)
    db.flush()
    case = Case(claim_id=claim.id, owner_id="yasmine", finder_id="amine", found_id=f.id, lost_id=lost.id,
                code="FI-5790", path="security", slot_day=day_start(n - 5 * DAY), slot_label="10:00 AM – 12:00 PM",
                status="resolved", resolved_at=n - 5 * DAY + HOUR, collected_at="Building 9 Security Office",
                created=t0 + 2 * HOUR)
    db.add(case)
    db.flush()
    for text, at in [("Found item reported", t0), ("Dropped at Security Office", t0 + HOUR),
                     ("Ownership verified privately", t0 + 2 * HOUR), ("Pickup booked", t0 + 3 * HOUR),
                     ("Collection confirmed", n - 5 * DAY + HOUR), ("Case resolved", n - 5 * DAY + HOUR + 1)]:
        db.add(CaseEvent(case_id=case.id, text=text, at=at))
    db.commit()


def init_db(reset: bool = False):
    """Create the tables, and load the demo data when the database is empty."""
    from .database import SessionLocal
    if reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if not db.get(User, "karim"):
            seed(db)
