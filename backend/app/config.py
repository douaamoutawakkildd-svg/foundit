"""Application settings, read from environment variables.

Every value has a safe default so the app runs locally with no setup.
On Render, the values are set in the dashboard (see render.yaml).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent            # backend/app
PROJECT_DIR = BASE_DIR.parent.parent                  # repository root
FRONTEND_DIR = PROJECT_DIR / "frontend"

# Database: SQLite file by default. Any SQLAlchemy URL works (for example a free
# PostgreSQL database from Neon): postgresql+psycopg://user:pass@host/db
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{BASE_DIR.parent / 'foundit.db'}"   # empty value -> SQLite
for _prefix in ("postgres://", "postgresql://"):   # URLs copied from Neon / Render use these prefixes
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]

# AI: Google Gemini free tier. Without a key, FoundIt uses its free rule-based fallback.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
AI_TIMEOUT_SECONDS = float(os.getenv("AI_TIMEOUT_SECONDS", "12"))

# Demo mode: demo accounts instead of AUI single sign-on, and a "reset demo" button.
DEMO_MODE = os.getenv("DEMO_MODE", "1") == "1"

# Campus time zone, used for "today" / "yesterday" labels.
CAMPUS_TZ = os.getenv("CAMPUS_TZ", "Africa/Casablanca")

# Rules (kept here so they are easy to find and to test)
MAX_ATTEMPTS = 2                    # FR-26: attempts per claim
MAX_LOCKED_CLAIMS_PER_WEEK = 3      # anti-guessing: failed checks before a user is blocked for 7 days
CHAT_CLOSE_AFTER_MS = 24 * 3600 * 1000   # FR-35
MAX_PHOTO_BYTES = 1024 * 1024       # NFR-06: stored photo at most 1 MB
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # what we accept before compressing
