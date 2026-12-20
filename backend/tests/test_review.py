from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import Batch, Post, Topic
from app.services.review import can_approve, can_redo


def test_failed_post_cannot_be_approved():
    assert can_approve("failed") is False
    assert can_approve("pending_review") is True
    assert can_approve("approved") is False
    assert can_redo("approved") is False
    assert can_redo("failed") is True


def _seed_post(status: str = "pending_review") -> int:
    db = SessionLocal()
    batch = Batch(
        promo_type="product",
        subject_name="面霜",
        core_message="修护",
        audience="上班族",
        visual_brief="白瓶",
        requested_count=1,
        status="pending_review",
    )
    db.add(batch)
    db.flush()
    topic = Topic(batch_id=batch.id, sort_order=1, title="厚涂还是薄涂")
    db.add(topic)
    db.flush()
    post = Post(
        batch_id=batch.id,
        topic_id=topic.id,
        title="晚上厚涂还是薄涂",
        body="正文",
        tags="秋冬保湿,屏障修护,敏感肌,面霜用法,换季护肤",
        status=status,
    )
    db.add(post)
    db.commit()
    post_id = post.id
    db.close()
    return post_id


def test_approve_pending_post():
    post_id = _seed_post()
    client = TestClient(app)
    response = client.post(f"/api/posts/{post_id}/approve")
    assert response.status_code == 200
    assert response.json()["status"] == "approved"


def test_approved_post_cannot_redo():
    post_id = _seed_post("approved")
    client = TestClient(app)
    response = client.post(f"/api/posts/{post_id}/redo", json={"mode": "all"})
    assert response.status_code == 400

