"""FoundIt: FastAPI application.

One server does two jobs:
  * /api/...  the REST API (JSON), documented automatically at /docs
  * /         the frontend (HTML, CSS, JavaScript) from the frontend/ folder

Run locally (from the backend folder):  uvicorn app.main:app --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .routers import auth, cases, claims, notifications, officer, photos, reports
from .security import current_user
from .seed import init_db

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FoundIt API",
    description="Lost and found for the AUI campus. Private by design.",
    version="1.0.0",
    lifespan=lifespan,
)

for r in (auth, photos, reports, claims, cases, notifications, officer):
    app.include_router(r.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.post("/api/demo/reset", tags=["meta"])
def reset_demo(_user=Depends(current_user)):
    """Demo only: delete everything and load the starting demo data again."""
    if not config.DEMO_MODE:
        raise HTTPException(404, "Not available.")
    init_db(reset=True)
    return {"ok": True}


# ---- frontend (must be last: it catches every other path) ----
app.mount("/static", StaticFiles(directory=config.FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(config.FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-cache"})
