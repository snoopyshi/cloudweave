from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AlbumImage, PostImage, ReferenceImage

router = APIRouter()


def _serve(path_str: str, filename: str):
    path = Path(path_str)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path, filename=filename)


@router.get("/api/files/{image_id}")
def get_post_image(image_id: int, db: Session = Depends(get_db)):
    image = db.get(PostImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="图片不存在")
    suffix = Path(image.file_path).suffix or ".png"
    name = "cover.png" if image.kind == "cover" else f"card-{image.sort_order}{suffix}"
    return _serve(image.file_path, name)


@router.get("/api/references/{image_id}")
def get_reference_image(image_id: int, db: Session = Depends(get_db)):
    image = db.get(ReferenceImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="参考图不存在")
    return _serve(image.file_path, image.original_name)


@router.get("/api/library/{image_id}")
def get_library_image(image_id: int, db: Session = Depends(get_db)):
    image = db.get(AlbumImage, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="素材图不存在")
    return _serve(image.file_path, image.original_name)
