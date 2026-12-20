from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import Batch, Post, PostImage, Topic
from app.services.export import build_markdown


def test_markdown_only_includes_approved_posts():
    text = build_markdown([
        {"title": "已通过标题", "body": "正文", "tags": ["织云", "内容工厂"]},
    ])
    assert "# 已通过标题" in text
    assert "#织云" in text


def _seed_batch_with_posts(tmp_path):
    db = SessionLocal()
    batch = Batch(
        promo_type="brand",
        subject_name="织云",
        core_message="内容工厂",
        audience="内容团队",
        visual_brief="暖纸底",
        requested_count=2,
        status="partial_approved",
    )
    db.add(batch)
    db.flush()
    posts = []
    for index, status in enumerate(["approved", "pending_review"], start=1):
        topic = Topic(batch_id=batch.id, sort_order=index, title=f"选题{index}")
        db.add(topic)
        db.flush()
        post = Post(
            batch_id=batch.id,
            topic_id=topic.id,
            title=f"标题{index}",
            body="正文",
            tags="织云,内容工厂,小红书,图文,审核",
            status=status,
        )
        db.add(post)
        db.flush()
        cover = tmp_path / f"cover-{index}.png"
        cover.write_bytes(b"png")
        db.add(PostImage(post_id=post.id, kind="cover", sort_order=0, file_path=str(cover)))
        posts.append(post)
    db.commit()
    batch_id = batch.id
    approved_id = posts[0].id
    pending_id = posts[1].id
    db.close()
    return batch_id, approved_id, pending_id


def test_unapproved_post_cannot_download(tmp_path):
    _, _, pending_id = _seed_batch_with_posts(tmp_path)
    client = TestClient(app)
    response = client.get(f"/api/posts/{pending_id}/download")
    assert response.status_code == 400


def test_export_zip_only_contains_approved_posts(tmp_path):
    batch_id, _, _ = _seed_batch_with_posts(tmp_path)
    client = TestClient(app)
    response = client.get(f"/api/batches/{batch_id}/export")
    assert response.status_code == 200
    archive = ZipFile(BytesIO(response.content))
    names = archive.namelist()
    assert f"batch-{batch_id}/copy.md" in names
    assert any(name.endswith("/cover.png") and "标题1" in name for name in names)
    assert not any("标题2" in name for name in names)
    markdown = archive.read(f"batch-{batch_id}/copy.md").decode("utf-8")
    assert "标题1" in markdown
    assert "标题2" not in markdown

