import json

from app.models import Batch, Post, PostImage, PostRevision, utcnow


def can_approve(status: str) -> bool:
    return status == "pending_review"


def can_redo(status: str) -> bool:
    return status in {"pending_review", "failed"}


def snapshot_revision(db, post: Post) -> PostRevision:
    images = [
        {"kind": image.kind, "sort_order": image.sort_order, "file_path": image.file_path}
        for image in sorted(post.images, key=lambda item: item.sort_order)
    ]
    revision = PostRevision(
        post_id=post.id,
        title=post.title or "",
        body=post.body or "",
        tags=post.tags or "",
        image_snapshot=json.dumps(images, ensure_ascii=False),
        created_at=utcnow(),
    )
    db.add(revision)
    return revision


def refresh_batch_status(db, batch_id: int) -> None:
    batch = db.get(Batch, batch_id)
    if batch is None:
        return
    posts = db.query(Post).filter_by(batch_id=batch_id).all()
    if not posts:
        if batch.status not in {"producing", "failed"}:
            batch.status = "pending_review"
        return
    statuses = {post.status for post in posts}
    if statuses & {"generating", "redoing"}:
        batch.status = "producing"
    elif statuses == {"approved"}:
        batch.status = "approved"
    elif "approved" in statuses:
        batch.status = "partial_approved"
    else:
        batch.status = "pending_review"


def replace_post_images(db, post: Post, images: list[dict]) -> None:
    db.query(PostImage).filter_by(post_id=post.id).delete()
    for image in images:
        db.add(PostImage(post_id=post.id, **image))
