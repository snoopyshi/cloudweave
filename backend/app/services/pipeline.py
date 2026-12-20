from app.ai.copywrite import generate_copy
from app.ai.images import generate_post_images
from app.ai.topics import generate_topics
from app.db import SessionLocal
from app.models import Batch, Post, PostImage, ReferenceImage, Topic
from app.services.review import refresh_batch_status, replace_post_images


def run_batch(batch_id: int) -> None:
    db = SessionLocal()
    try:
        _run_batch(batch_id, db)
    finally:
        db.close()


def _brief_from_batch(batch: Batch) -> dict:
    return {
        "promo_type": batch.promo_type,
        "subject_name": batch.subject_name,
        "core_message": batch.core_message,
        "audience": batch.audience,
        "visual_brief": batch.visual_brief,
        "requested_count": batch.requested_count,
    }


def _run_batch(batch_id: int, db) -> None:
    batch = db.get(Batch, batch_id)
    if batch is None:
        return
    brief = _brief_from_batch(batch)
    refs = [row.file_path for row in db.query(ReferenceImage).filter_by(batch_id=batch_id)]
    try:
        topics = generate_topics(brief)
    except Exception:
        batch.status = "pending_review"
        db.commit()
        return
    for index, topic_title in enumerate(topics, start=1):
        topic = Topic(batch_id=batch_id, sort_order=index, title=topic_title)
        db.add(topic)
        db.flush()
        post = Post(batch_id=batch_id, topic_id=topic.id, status="generating")
        db.add(post)
        db.flush()
        try:
            copy = generate_copy(brief, topic_title)
            images = generate_post_images(brief, topic_title, copy, batch_id, post.id, refs)
            post.title = copy["title"]
            post.body = copy["body"]
            post.tags = ",".join(copy["tags"])
            for image in images:
                db.add(PostImage(post_id=post.id, **image))
            post.status = "pending_review"
            post.error_message = ""
        except Exception as exc:
            post.status = "failed"
            post.error_message = str(exc)
        db.commit()
    refresh_batch_status(db, batch_id)
    db.commit()


def run_redo(post_id: int, mode: str) -> None:
    db = SessionLocal()
    try:
        _run_redo(post_id, mode, db)
    finally:
        db.close()


def _run_redo(post_id: int, mode: str, db) -> None:
    post = db.get(Post, post_id)
    if post is None:
        return
    batch = db.get(Batch, post.batch_id)
    topic_title = post.topic.title if post.topic else post.title
    brief = _brief_from_batch(batch)
    refs = [row.file_path for row in db.query(ReferenceImage).filter_by(batch_id=batch.id)]
    try:
        copy = {
            "title": post.title,
            "body": post.body,
            "tags": [item for item in (post.tags or "").split(",") if item],
        }
        if mode in {"copy", "all"}:
            copy = generate_copy(brief, topic_title)
            post.title = copy["title"]
            post.body = copy["body"]
            post.tags = ",".join(copy["tags"])
        if mode in {"images", "all"}:
            images = generate_post_images(brief, topic_title, copy, batch.id, post.id, refs)
            replace_post_images(db, post, images)
        post.status = "pending_review"
        post.error_message = ""
    except Exception as exc:
        post.status = "failed"
        post.error_message = str(exc)
    db.commit()
    refresh_batch_status(db, batch.id)
    db.commit()

