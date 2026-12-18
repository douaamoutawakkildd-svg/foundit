"""Photo upload (with AI recognition for finders) and photo download."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session as DB

from ..config import MAX_UPLOAD_BYTES
from ..database import get_db
from ..models import Photo, User
from ..security import current_user
from ..services import ai
from ..services.photos import BadPhoto, compress
from ..services.timeutil import now_ms

router = APIRouter(prefix="/api/photos", tags=["photos"])


@router.post("")
def upload(file: UploadFile = File(...), analyze: bool = Form(False),
           user: User = Depends(current_user), db: DB = Depends(get_db)):
    raw = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "This photo is too large (15 MB max).")
    try:
        data = compress(raw)
    except BadPhoto as e:
        raise HTTPException(415, str(e)) from e
    photo = Photo(data=data, content_type="image/jpeg", uploader_id=user.id, created=now_ms())
    db.add(photo)
    db.commit()
    out = {"id": photo.id, "url": f"/api/photos/{photo.id}", "kb": round(len(data) / 1024)}
    if analyze:
        out["ai"] = ai.analyze_photo(data)
    return out


@router.get("/{photo_id}")
def download(photo_id: int, db: DB = Depends(get_db)):
    photo = db.get(Photo, photo_id)
    if not photo:
        raise HTTPException(404, "Photo not found.")
    return Response(photo.data, media_type=photo.content_type, headers={"Cache-Control": "public, max-age=86400"})
