import io
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Use a fresh temporary database for the tests, and no AI key (tests must be free and offline).
_tmp = tempfile.mkdtemp()
# Set TEST_DATABASE_URL to run the same tests on PostgreSQL.
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["GEMINI_API_KEY"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import init_db  # noqa: E402


@pytest.fixture()
def client():
    init_db(reset=True)
    with TestClient(app) as c:
        yield c


def login(client, user_id: str) -> dict:
    token = client.post("/api/auth/login", json={"user_id": user_id}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def jpeg(colour=(20, 20, 24), size=(600, 400)) -> bytes:
    """A small test photo: a dark object on a green background."""
    im = Image.new("RGB", size, (60, 140, 70))
    w, h = size
    im.paste(Image.new("RGB", (w // 2, h // 3), colour), (w // 4, h // 3))
    buf = io.BytesIO()
    im.save(buf, "JPEG")
    return buf.getvalue()
