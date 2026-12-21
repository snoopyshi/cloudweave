from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.models import Album, AlbumImage
from app.services.storage import save_library

router = APIRouter()


class AlbumPayload(BaseModel):
    name: str = ""


def serialize_album(album: Album) -> dict:
    images = sorted(album.images, key=lambda item: item.id)
    return {
        "id": album.id,
        "name": album.name,
        "image_count": len(images),
        "created_at": album.created_at.isoformat() if album.created_at else None,
        "images": [
            {
                "id": image.id,
                "original_name": image.original_name,
                "file_path": image.file_path,
                "url": f"/api/library/{image.id}",
            }
            for image in images
        ],
    }


def load_album(db: Session, album_id: int) -> Album | None:
    return (
        db.query(Album)
        .options(selectinload(Album.images))
        .filter(Album.id == album_id)
        .one_or_none()
    )


@router.get("/api/albums")
def list_albums(db: Session = Depends(get_db)):
    albums = db.query(Album).options(selectinload(Album.images)).order_by(Album.id.asc()).all()
    return [serialize_album(album) for album in albums]


@router.post("/api/albums")
def create_album(payload: AlbumPayload, db: Session = Depends(get_db)):
    name = (payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="相册名称不能为空")
    album = Album(name=name)
    db.add(album)
    db.commit()
    db.refresh(album)
    album = load_album(db, album.id)
    return serialize_album(album)


@router.patch("/api/albums/{album_id}")
def rename_album(album_id: int, payload: AlbumPayload, db: Session = Depends(get_db)):
    album = load_album(db, album_id)
    if album is None:
        raise HTTPException(status_code=404, detail="相册不存在")
    name = (payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="相册名称不能为空")
    album.name = name
    db.commit()
    album = load_album(db, album_id)
    return serialize_album(album)


@router.post("/api/albums/{album_id}/images")
async def upload_album_images(
    album_id: int,
    files: list[UploadFile] | None = File(None),
    db: Session = Depends(get_db),
):
    album = load_album(db, album_id)
    if album is None:
        raise HTTPException(status_code=404, detail="相册不存在")
    saved = 0
    for upload in files or []:
        if not upload.filename:
            continue
        content = await upload.read()
        if not content:
            continue
        stored_name = f"{uuid4().hex}_{upload.filename}"
        path = save_library(album.id, stored_name, content)
        db.add(AlbumImage(album_id=album.id, file_path=path, original_name=upload.filename))
        saved += 1
    if saved == 0:
        raise HTTPException(status_code=400, detail="请至少上传一张图片")
    db.commit()
    album = load_album(db, album_id)
    return serialize_album(album)
