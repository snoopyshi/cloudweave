from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session, object_session, selectinload

from app.db import get_db
from app.models import Batch, BatchRoute, Post, ReferenceImage
from app.services.brief import validate_brief
from app.services.export import build_batch_zip
from app.services.library import get_or_create_route
from app.services.pipeline import run_batch
from app.services.storage import save_upload
from app.services.usage import ZERO_USAGE, summarize_batch_usage, summarize_post_usage

router = APIRouter()


def _split_tags(tags: str) -> list[str]:
    return [item for item in (tags or "").split(",") if item]


def serialize_image(image) -> dict:
    return {
        "id": image.id,
        "kind": image.kind,
        "sort_order": image.sort_order,
        "file_path": image.file_path,
        "url": f"/api/files/{image.id}",
    }


def serialize_revision(revision) -> dict:
    return {
        "id": revision.id,
        "title": revision.title,
        "body": revision.body,
        "tags": _split_tags(revision.tags),
        "image_snapshot": revision.image_snapshot,
        "created_at": revision.created_at.isoformat() if revision.created_at else None,
    }


def serialize_post(post: Post, include_revisions: bool = True) -> dict:
    images = sorted(post.images, key=lambda item: item.sort_order)
    payload = {
        "id": post.id,
        "batch_id": post.batch_id,
        "topic_id": post.topic_id,
        "title": post.title,
        "body": post.body,
        "tags": _split_tags(post.tags),
        "status": post.status,
        "error_message": post.error_message,
        "images": [serialize_image(image) for image in images],
        "usage": _post_usage(post),
    }
    if include_revisions:
        payload["revisions"] = [serialize_revision(item) for item in post.revisions]
    return payload


def _batch_usage(batch: Batch) -> dict:
    db = object_session(batch)
    if db is None:
        return dict(ZERO_USAGE)
    return summarize_batch_usage(db, batch.id)


def _post_usage(post: Post) -> dict:
    db = object_session(post)
    if db is None:
        return dict(ZERO_USAGE)
    return summarize_post_usage(db, post.id)


def serialize_batch_summary(batch: Batch) -> dict:
    created = batch.created_at.isoformat() if isinstance(batch.created_at, datetime) else batch.created_at
    return {
        "id": batch.id,
        "promo_type": batch.promo_type,
        "subject_name": batch.subject_name,
        "requested_count": batch.requested_count,
        "status": batch.status,
        "created_at": created,
        "usage": _batch_usage(batch),
        "image_source": _image_source(batch),
        "error_message": _batch_error(batch),
    }


def _route_for(batch: Batch) -> BatchRoute | None:
    db = object_session(batch)
    if db is None:
        return None
    return db.get(BatchRoute, batch.id)


def _image_source(batch: Batch) -> str:
    route = _route_for(batch)
    if route is None:
        return "generate"
    return route.image_source or "generate"


def _batch_error(batch: Batch) -> str:
    route = _route_for(batch)
    if route is None:
        return ""
    return route.error_message or ""


def serialize_batch_detail(batch: Batch) -> dict:
    payload = serialize_batch_summary(batch)
    payload.update(
        {
            "core_message": batch.core_message,
            "audience": batch.audience,
            "visual_brief": batch.visual_brief,
            "references": [
                {
                    "id": item.id,
                    "original_name": item.original_name,
                    "file_path": item.file_path,
                    "url": f"/api/references/{item.id}",
                }
                for item in batch.references
            ],
            "topics": [
                {"id": topic.id, "sort_order": topic.sort_order, "title": topic.title}
                for topic in sorted(batch.topics, key=lambda item: item.sort_order)
            ],
            "posts": [serialize_post(post) for post in sorted(batch.posts, key=lambda item: item.id)],
        }
    )
    return payload


def load_batch(db: Session, batch_id: int) -> Batch | None:
    return (
        db.query(Batch)
        .options(
            selectinload(Batch.references),
            selectinload(Batch.topics),
            selectinload(Batch.posts).selectinload(Post.images),
            selectinload(Batch.posts).selectinload(Post.revisions),
        )
        .filter(Batch.id == batch_id)
        .one_or_none()
    )


@router.get("/api/batches")
def list_batches(db: Session = Depends(get_db)):
    batches = db.query(Batch).order_by(Batch.created_at.desc(), Batch.id.desc()).all()
    return [serialize_batch_summary(batch) for batch in batches]


@router.post("/api/batches")
async def create_batch(
    background_tasks: BackgroundTasks,
    promo_type: str = Form(""),
    subject_name: str = Form(""),
    core_message: str = Form(""),
    audience: str = Form(""),
    visual_brief: str = Form(""),
    requested_count: str = Form("0"),
    image_source: str = Form(""),
    references: list[UploadFile] | None = File(None),
    db: Session = Depends(get_db),
):
    try:
        brief = validate_brief(
            {
                "promo_type": promo_type,
                "subject_name": subject_name,
                "core_message": core_message,
                "audience": audience,
                "visual_brief": visual_brief,
                "requested_count": requested_count,
            }
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    source = (image_source or "").strip()
    if brief["promo_type"] == "school":
        if source not in {"generate", "library"}:
            raise HTTPException(status_code=400, detail="学校或机构宣传必须选择生成配图或素材库组帖路径")
    else:
        if source == "library":
            raise HTTPException(status_code=400, detail="素材库组帖只用于学校或机构宣传")
        source = "generate"

    batch = Batch(
        promo_type=brief["promo_type"],
        subject_name=brief["subject_name"],
        core_message=brief["core_message"],
        audience=brief["audience"],
        visual_brief=brief["visual_brief"],
        requested_count=brief["requested_count"],
        status="producing",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    get_or_create_route(db, batch.id, source)
    db.commit()

    for upload in references or []:
        if not upload.filename:
            continue
        content = await upload.read()
        if not content:
            continue
        stored_name = f"{uuid4().hex}_{upload.filename}"
        path = save_upload(batch.id, stored_name, content)
        db.add(
            ReferenceImage(
                batch_id=batch.id,
                file_path=path,
                original_name=upload.filename,
            )
        )
    db.commit()
    background_tasks.add_task(run_batch, batch.id)
    return serialize_batch_summary(batch)


@router.get("/api/batches/{batch_id}")
def get_batch(batch_id: int, db: Session = Depends(get_db)):
    batch = load_batch(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return serialize_batch_detail(batch)


@router.get("/api/batches/{batch_id}/export")
def export_batch(batch_id: int, db: Session = Depends(get_db)):
    batch = load_batch(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    approved = [post for post in batch.posts if post.status == "approved"]
    if not approved:
        raise HTTPException(status_code=400, detail="没有已通过的帖子，不能导出")
    content = build_batch_zip(batch.id, list(batch.posts))
    filename = f"batch-{batch.id}.zip"
    return Response(
        content=content,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
