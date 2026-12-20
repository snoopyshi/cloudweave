from fastapi.testclient import TestClient
from app.main import app

def test_create_batch_starts_producing(monkeypatch):
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    client = TestClient(app)
    response = client.post(
        "/api/batches",
        data={
            "promo_type": "product",
            "subject_name": "秋冬保湿面霜",
            "core_message": "修护屏障",
            "audience": "上班族",
            "visual_brief": "白色圆柱瓶身",
            "requested_count": "2",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "producing"
    assert body["requested_count"] == 2


def test_run_batch_opens_own_session_and_creates_posts(monkeypatch, tmp_path):
    from io import BytesIO

    from PIL import Image

    from app.db import SessionLocal
    from app.models import Batch, Post
    from app.services.pipeline import run_batch

    def fake_png():
        image = Image.new("RGB", (32, 32), "white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    monkeypatch.setattr(
        "app.services.pipeline.generate_topics",
        lambda brief: ["选题甲", "选题乙"],
    )
    monkeypatch.setattr(
        "app.services.pipeline.generate_copy",
        lambda brief, topic: {
            "title": topic[:20],
            "body": "正文内容",
            "tags": ["标签一", "标签二", "标签三", "标签四", "标签五"],
        },
    )
    monkeypatch.setattr("app.ai.images.generate_image", lambda prompt, refs: fake_png())
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path))

    db = SessionLocal()
    batch = Batch(
        promo_type="school",
        subject_name="江南大学",
        core_message="设计学科实力",
        audience="高中生和家长",
        visual_brief="江南园林式校园",
        requested_count=2,
        status="producing",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    batch_id = batch.id
    db.close()

    run_batch(batch_id)

    db = SessionLocal()
    stored = db.get(Batch, batch_id)
    posts = db.query(Post).filter_by(batch_id=batch_id).all()
    assert stored.status == "pending_review"
    assert len(posts) == 2
    assert all(post.status == "pending_review" for post in posts)
    db.close()
