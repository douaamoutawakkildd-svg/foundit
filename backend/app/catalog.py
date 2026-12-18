"""Fixed lists used by the whole app (FR-05, FR-08).

The frontend downloads these lists from GET /api/meta, so there is one source of truth.
Icons are names from the Lucide icon set used by the frontend.
"""

# id, short name, plural name, icon
TYPES = [
    ("usb", "USB drive", "USB drives", "usb"),
    ("phone", "Phone", "Phones", "smartphone"),
    ("laptop", "Laptop / tablet", "Laptops and tablets", "laptop"),
    ("charger", "Charger", "Chargers and cables", "plug"),
    ("audio", "Headphones", "Headphones and earphones", "headphones"),
    ("keys", "Keys", "Keys", "key-round"),
    ("wallet", "Wallet / cards", "Wallets and cards", "wallet"),
    ("id", "ID card", "ID cards", "id-card"),
    ("bag", "Bag", "Bags", "backpack"),
    ("glasses", "Glasses", "Glasses", "glasses"),
    ("bottle", "Bottle", "Water bottles", "cup-soda"),
    ("book", "Notebook", "Books and notebooks", "notebook"),
    ("jewel", "Jewelry / watch", "Jewelry and watches", "watch"),
    ("clothing", "Clothing", "Clothing", "shirt"),
    ("other", "Other", "Other", "package"),
]
TYPE_IDS = [t[0] for t in TYPES]

# name, hex, colours that look close (used by the "similar items" search)
COLOURS = [
    ("Black", "#1d1d22", ["Grey"]),
    ("White", "#f4f4f4", ["Silver", "Grey"]),
    ("Grey", "#8a8a93", ["Silver", "Black", "White"]),
    ("Silver", "#c7cbd3", ["Grey", "White", "Gold"]),
    ("Blue", "#2f6fe0", ["Purple"]),
    ("Red", "#d83a3a", ["Pink", "Brown"]),
    ("Green", "#2f9a5a", []),
    ("Pink", "#ef8fbf", ["Red", "Purple"]),
    ("Yellow", "#f2c230", ["Gold"]),
    ("Brown", "#7b5232", ["Red", "Gold"]),
    ("Gold", "#c9a646", ["Yellow", "Brown", "Silver"]),
    ("Purple", "#7c3aed", ["Blue", "Pink"]),
]
COLOUR_NAMES = [c[0] for c in COLOURS]
NEAR_COLOURS = {c[0]: c[2] for c in COLOURS}

# Area categories. The owner picks areas; the finder picks one exact place.
CATS = [
    ("class", "Classrooms & lecture halls", "school"),
    ("library", "Library", "library"),
    ("food", "Cafeteria & food", "utensils"),
    ("labs", "Labs", "flask-conical"),
    ("offices", "Offices", "briefcase"),
    ("center", "Student center", "store"),
    ("dorms", "Dorms", "bed-double"),
    ("sports", "Sports & gym", "dumbbell"),
    ("outdoors", "Outdoors, gate & parking", "trees"),
    ("security", "Security Office", "shield"),
    ("unknown", "I don't know", "circle-help"),
]
CAT_NAMES = {c[0]: c[1] for c in CATS}

# exact place, area category, building
PLACES = [
    ("Engineering Building · Lecture Hall A", "class", "Engineering"),
    ("Engineering Building · Lecture Hall B", "class", "Engineering"),
    ("Engineering Building · Labs", "labs", "Engineering"),
    ("NAB · Classrooms", "class", "NAB"),
    ("Building 3 · Classrooms", "class", "Building 3"),
    ("Building 4 · Classrooms", "class", "Building 4"),
    ("Building 6 · Classrooms", "class", "Building 6"),
    ("Library · Ground floor", "library", "Library"),
    ("Library · Upper floor", "library", "Library"),
    ("Cafeteria", "food", "Cafeteria"),
    ("Coffee shop", "food", "Coffee shop"),
    ("Student center", "center", "Student center"),
    ("Faculty offices", "offices", "Offices"),
    ("Dorms", "dorms", "Dorms"),
    ("Sports complex", "sports", "Sports complex"),
    ("Main gate", "outdoors", "Main gate"),
    ("Parking", "outdoors", "Parking"),
    ("Building 9 · Security Office", "security", "Building 9"),
]
PLACE_NAMES = [p[0] for p in PLACES]
BUILDINGS = ["Engineering", "NAB", "Building 3", "Building 4", "Building 6"]

HANDOVER_PLACES = [
    "Engineering Building · Reception",
    "Library · Front desk",
    "Student center · Info desk",
    "Building 9 · Security Office",
    "Cafeteria · Cashier area",
]
SECURITY_OFFICE = "Building 9 Security Office"


def place_info(name: str) -> dict:
    for p in PLACES:
        if p[0] == name:
            return {"name": p[0], "cat": p[1], "bld": p[2]}
    return {"name": name, "cat": "unknown", "bld": ""}


def type_short(type_id: str) -> str:
    for t in TYPES:
        if t[0] == type_id:
            return t[1]
    return "Item"


def type_noun(type_id: str) -> str:
    """Lower-case noun used in sentences: "your USB drive", "your headphones"."""
    special = {"usb": "USB drive", "id": "ID card", "audio": "headphones", "laptop": "laptop",
               "wallet": "wallet", "jewel": "watch", "other": "item"}
    return special.get(type_id, type_short(type_id).lower())


def meta() -> dict:
    return {
        "types": [{"id": t[0], "short": t[1], "name": t[2], "icon": t[3]} for t in TYPES],
        "colours": [{"name": c[0], "hex": c[1]} for c in COLOURS],
        "cats": [{"id": c[0], "name": c[1], "icon": c[2]} for c in CATS],
        "places": [{"name": p[0], "cat": p[1], "bld": p[2]} for p in PLACES],
        "buildings": BUILDINGS,
        "handover_places": HANDOVER_PLACES,
    }
