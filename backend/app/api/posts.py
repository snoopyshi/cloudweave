from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session, selectinload

from app.api.batches import serialize_post
from app.db import get_db
from app.models import Post
from app.schemas import RedoRequest
from app.services.export import build_post_zip
from app.services.pipeline import run_redo
from app.services.review import can_approve, can_redo, refresh_batch_status, snapshot_revision

router = APIRouter()


def load_post(db: Session, post_id: int) -> Post | None:
    return (
        db.query(Post)
        .options(selectinload(Post.images), selectinload(Post.revisions), selectinload(Post.topic))
        .filter(Post.id == post_id)
        .one_or_none()
    )


@router.get("/api/posts/{post_id}")
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = load_post(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="帖子不存在")
    return serialize_post(post)


@router.post("/api/posts/{post_id}/approve")
def approve_post(post_id: int, db: Session = Depends(get_db)):
    post = load_post(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if not can_approve(post.status):
        raise HTTPException(status_code=400, detail="当前状态不能通过")
    post.status = "approved"
    refresh_batch_status(db, post.batch_id)
    db.commit()
    db.refresh(post)
    return serialize_post(post)


@router.post("/api/posts/{post_id}/redo")
def redo_post(
    post_id: int,
    payload: RedoRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    post = load_post(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if not can_redo(post.status):
        raise HTTPException(status_code=400, detail="已通过的帖子不能重做")
    snapshot_revision(db, post)
    post.status = "redoing"
    refresh_batch_status(db, post.batch_id)
    db.commit()
    background_tasks.add_task(run_redo, post.id, payload.mode)
    db.refresh(post)
    return serialize_post(post)


@router.get("/api/posts/{post_id}/download")
def download_post(post_id: int, db: Session = Depends(get_db)):
    post = load_post(db, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if post.status != "approved":
        raise HTTPException(status_code=400, detail="未通过的帖子不能下载")
    content = build_post_zip(post)
    filename = f"post-{post.id}.zip"
    return Response(
        content=content,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
