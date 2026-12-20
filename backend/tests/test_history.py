from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import Batch, Post, PostRevision, ReferenceImage, Topic


def test_history_lists_batches():
    client = TestClient(app)
    response = client.get("/api/batches")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_history_detail_includes_brief_references_and_revisions():
    db = SessionLocal()
    batch = Batch(
        promo_type="school",
        subject_name="江南大学",
        core_message="设计学科实力",
        audience="高中生和家长",
        visual_brief="江南园林式校园",
        requested_count=1,
        status="pending_review",
    )
    db.add(batch)
    db.flush()
    db.add(ReferenceImage(batch_id=batch.id, file_path="/tmp/ref.png", original_name="campus.png"))
    topic = Topic(batch_id=batch.id, sort_order=1, title="校园一日")
    db.add(topic)
    db.flush()
    post = Post(
        batch_id=batch.id,
        topic_id=topic.id,
        title="江南大学的一天",
        body="正文",
        tags="校园,设计,江南,大学,日常",
        status="pending_review",
    )
    db.add(post)
    db.flush()
    db.add(
        PostRevision(
            post_id=post.id,
            title="旧标题",
            body="旧正文",
            tags="旧标签",
            image_snapshot="[]",
        )
    )
    db.commit()
    batch_id = batch.id
    db.close()

    client = TestClient(app)
    listing = client.get("/api/batches").json()
    assert listing[0]["id"] == batch_id
    detail = client.get(f"/api/batches/{batch_id}").json()
    assert detail["visual_brief"] == "江南园林式校园"
    assert detail["references"][0]["original_name"] == "campus.png"
    assert detail["topics"][0]["title"] == "校园一日"
    assert detail["posts"][0]["revisions"][0]["title"] == "旧标题"
