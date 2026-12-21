from app.ai.copywrite import generate_copy
from app.ai.images import generate_post_images
from app.ai.topics import generate_topics
from app.db import SessionLocal
from app.models import Batch, Post, PostImage, ReferenceImage, Topic
from app.services.library import (
    compose_library_post_images,
    get_or_create_route,
    load_album_dicts,
    match_albums,
    matched_album_image_paths,
    parse_album_ids,
    pick_library_images,
    route_image_source,
)
from app.services.review import refresh_batch_status, replace_post_images
from app.services.usage import usage_scope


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


def _fail_batch(db, batch: Batch, message: str) -> None:
    route = get_or_create_route(db, batch.id, route_image_source(db, batch.id))
    route.error_message = message
    batch.status = "failed"
    db.commit()


def _run_library_batch(batch: Batch, db) -> None:
    brief = _brief_from_batch(batch)
    route = get_or_create_route(db, batch.id, "library")
    matched = match_albums(batch.core_message, load_album_dicts(db))
    if not matched:
        _fail_batch(db, batch, "主题匹配不到相册，请修改主题或相册名称")
        return
    album_ids = [item["id"] for item in matched]
    route.matched_album_ids = ",".join(str(item) for item in album_ids)
    image_paths = matched_album_image_paths(db, album_ids)
    if not image_paths:
        _fail_batch(db, batch, "已匹配相册没有图片，请先上传素材")
        return
    db.commit()
    try:
        with usage_scope(batch_id=batch.id, call_type="topics"):
            topics = generate_topics(brief)
    except Exception:
        batch.status = "pending_review"
        db.commit()
        return
    used_paths: set[str] = set()
    for index, topic_title in enumerate(topics, start=1):
        topic = Topic(batch_id=batch.id, sort_order=index, title=topic_title)
        db.add(topic)
        db.flush()
        post = Post(batch_id=batch.id, topic_id=topic.id, status="generating")
        db.add(post)
        db.flush()
        db.commit()
        try:
            with usage_scope(batch_id=batch.id, post_id=post.id, call_type="copy"):
                copy = generate_copy(brief, topic_title)
            chosen, used_paths = pick_library_images(image_paths, used_paths, 5)
            images = compose_library_post_images(chosen, batch.id, post.id)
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
    refresh_batch_status(db, batch.id)
    db.commit()


def _run_batch(batch_id: int, db) -> None:
    batch = db.get(Batch, batch_id)
    if batch is None:
        return
    if route_image_source(db, batch_id) == "library":
        _run_library_batch(batch, db)
        return
    brief = _brief_from_batch(batch)
    refs = [row.file_path for row in db.query(ReferenceImage).filter_by(batch_id=batch_id)]
    try:
        with usage_scope(batch_id=batch_id, call_type="topics"):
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
        db.commit()
        try:
            with usage_scope(batch_id=batch_id, post_id=post.id, call_type="copy"):
                copy = generate_copy(brief, topic_title)
            with usage_scope(batch_id=batch_id, post_id=post.id, call_type="image"):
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


def _library_images_for_redo(db, batch: Batch, post: Post) -> list[dict]:
    route = get_or_create_route(db, batch.id, "library")
    album_ids = parse_album_ids(route.matched_album_ids)
    if not album_ids:
        matched = match_albums(batch.core_message, load_album_dicts(db))
        album_ids = [item["id"] for item in matched]
        route.matched_album_ids = ",".join(str(item) for item in album_ids)
    image_paths = matched_album_image_paths(db, album_ids)
    if not image_paths:
        raise ValueError("已匹配相册没有图片，请先上传素材")
    chosen, _used = pick_library_images(image_paths, set(), 5)
    return compose_library_post_images(chosen, batch.id, post.id)


def _run_redo(post_id: int, mode: str, db) -> None:
    post = db.get(Post, post_id)
    if post is None:
        return
    batch = db.get(Batch, post.batch_id)
    topic_title = post.topic.title if post.topic else post.title
    brief = _brief_from_batch(batch)
    refs = [row.file_path for row in db.query(ReferenceImage).filter_by(batch_id=batch.id)]
    library_mode = route_image_source(db, batch.id) == "library"
    try:
        copy = {
            "title": post.title,
            "body": post.body,
            "tags": [item for item in (post.tags or "").split(",") if item],
        }
        if mode in {"copy", "all"}:
            with usage_scope(batch_id=batch.id, post_id=post.id, call_type="copy", is_redo=True):
                copy = generate_copy(brief, topic_title)
            post.title = copy["title"]
            post.body = copy["body"]
            post.tags = ",".join(copy["tags"])
        if mode in {"images", "all"}:
            if library_mode:
                images = _library_images_for_redo(db, batch, post)
            else:
                with usage_scope(batch_id=batch.id, post_id=post.id, call_type="image", is_redo=True):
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
