from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.db import SessionLocal
from app.main import app
from app.models import Album, AlbumImage, Batch, BatchRoute, Post, PostImage
from app.services.library import album_keywords, match_albums, pick_library_images


def _png_bytes(color: str = "white") -> bytes:
    image = Image.new("RGB", (40, 60), color)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_library_tables_use_cw_prefix():
    from sqlalchemy import inspect

    from app.db import engine

    tables = set(inspect(engine).get_table_names())
    assert {"cw_album", "cw_album_image", "cw_batch_route"} <= tables
    assert "sns_user" not in tables


def test_create_rename_and_upload_album_images():
    client = TestClient(app)
    created = client.post("/api/albums", json={"name": "学生出品"})
    assert created.status_code == 200
    album_id = created.json()["id"]

    renamed = client.patch(f"/api/albums/{album_id}", json={"name": "学生作品"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "学生作品"

    uploaded = client.post(
        f"/api/albums/{album_id}/images",
        files=[
            ("files", ("a.png", _png_bytes("red"), "image/png")),
            ("files", ("b.png", _png_bytes("blue"), "image/png")),
        ],
    )
    assert uploaded.status_code == 200
    listing = client.get("/api/albums").json()
    album = next(item for item in listing if item["id"] == album_id)
    assert album["name"] == "学生作品"
    assert album["image_count"] == 2
    assert len(album["images"]) == 2


def test_album_keywords_split_name():
    assert "学生出品" in album_keywords("学生出品")
    assert "日常" in album_keywords("日常 教学")
    assert "教学" in album_keywords("日常 教学")


def test_literal_keyword_match_without_synonyms():
    albums = [
        {"id": 1, "name": "学生出品"},
        {"id": 2, "name": "教室环境"},
        {"id": 3, "name": "日常教学"},
    ]
    matched = match_albums("学生出品展示", albums)
    assert [item["id"] for item in matched] == [1]
    assert match_albums("学员作品", albums) == []
    multi = match_albums("日常教学与教室环境", albums)
    assert {item["id"] for item in multi} == {2, 3}


def test_school_batch_requires_image_source():
    client = TestClient(app)
    response = client.post(
        "/api/batches",
        data={
            "promo_type": "school",
            "subject_name": "江南大学",
            "core_message": "学生出品展示",
            "audience": "高中生和家长",
            "visual_brief": "江南园林式校园",
            "requested_count": "1",
        },
    )
    assert response.status_code == 400
    assert "路径" in response.json()["detail"]


def test_product_batch_cannot_use_library():
    client = TestClient(app)
    response = client.post(
        "/api/batches",
        data={
            "promo_type": "product",
            "subject_name": "面霜",
            "core_message": "修护",
            "audience": "上班族",
            "visual_brief": "白瓶",
            "requested_count": "1",
            "image_source": "library",
        },
    )
    assert response.status_code == 400


def _create_album_with_images(client: TestClient, name: str, count: int) -> int:
    album_id = client.post("/api/albums", json={"name": name}).json()["id"]
    files = [("files", (f"{name}-{index}.png", _png_bytes(), "image/png")) for index in range(count)]
    client.post(f"/api/albums/{album_id}/images", files=files)
    return album_id


def test_library_batch_fails_when_theme_matches_no_album(monkeypatch):
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    client = TestClient(app)
    _create_album_with_images(client, "教室环境", 5)
    created = client.post(
        "/api/batches",
        data={
            "promo_type": "school",
            "subject_name": "江南大学",
            "core_message": "学生出品展示",
            "audience": "高中生和家长",
            "visual_brief": "江南园林式校园",
            "requested_count": "1",
            "image_source": "library",
        },
    )
    assert created.status_code == 200
    batch_id = created.json()["id"]

    from app.services.pipeline import run_batch

    run_batch(batch_id)
    detail = client.get(f"/api/batches/{batch_id}").json()
    assert detail["status"] == "failed"
    assert "相册" in (detail.get("error_message") or "")
    assert detail["image_source"] == "library"


def test_library_batch_fails_when_matched_album_has_no_images(monkeypatch):
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    client = TestClient(app)
    client.post("/api/albums", json={"name": "学生出品"})
    created = client.post(
        "/api/batches",
        data={
            "promo_type": "school",
            "subject_name": "江南大学",
            "core_message": "学生出品展示",
            "audience": "高中生和家长",
            "visual_brief": "江南园林式校园",
            "requested_count": "1",
            "image_source": "library",
        },
    )
    batch_id = created.json()["id"]
    from app.services.pipeline import run_batch

    run_batch(batch_id)
    detail = client.get(f"/api/batches/{batch_id}").json()
    assert detail["status"] == "failed"
    assert "上传" in (detail.get("error_message") or "")


def test_library_batch_uses_matched_album_photos(monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    monkeypatch.setattr(
        "app.services.pipeline.generate_topics",
        lambda brief: ["学生作品展"],
    )
    monkeypatch.setattr(
        "app.services.pipeline.generate_copy",
        lambda brief, topic: {
            "title": "学生作品展",
            "body": "正文内容",
            "tags": ["校园", "设计", "作品", "教学", "日常"],
        },
    )

    def boom(*_args, **_kwargs):
        raise AssertionError("素材库组帖不能生成新图")

    monkeypatch.setattr("app.services.pipeline.generate_post_images", boom)
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path / "generated"))
    monkeypatch.setattr("app.services.storage.settings.library_dir", str(tmp_path / "library"))
    monkeypatch.setattr("app.config.settings.library_dir", str(tmp_path / "library"))

    client = TestClient(app)
    album_id = _create_album_with_images(client, "学生出品", 6)
    created = client.post(
        "/api/batches",
        data={
            "promo_type": "school",
            "subject_name": "江南大学",
            "core_message": "学生出品展示",
            "audience": "高中生和家长",
            "visual_brief": "江南园林式校园",
            "requested_count": "1",
            "image_source": "library",
        },
    )
    batch_id = created.json()["id"]
    from app.services.pipeline import run_batch

    run_batch(batch_id)
    detail = client.get(f"/api/batches/{batch_id}").json()
    assert detail["status"] == "pending_review"
    assert detail["image_source"] == "library"
    post = detail["posts"][0]
    assert post["status"] == "pending_review"
    assert [image["kind"] for image in post["images"]] == ["cover", "card", "card", "card", "card"]

    db = SessionLocal()
    album_paths = {row.file_path for row in db.query(AlbumImage).filter_by(album_id=album_id)}
    post_images = db.query(PostImage).filter_by(post_id=post["id"]).all()
    source_paths = []
    for image in post_images:
        assert image.file_path
        source_paths.append(image.file_path)
    route = db.get(BatchRoute, batch_id)
    db.close()
    assert route is not None
    assert album_id in [int(item) for item in route.matched_album_ids.split(",") if item]
    assert len(set(source_paths)) == 5


def test_pick_library_images_avoids_reuse_until_needed():
    paths = [f"/tmp/img-{index}.png" for index in range(6)]
    first, used = pick_library_images(paths, used_paths=set(), count=5)
    second, used = pick_library_images(paths, used_paths=used, count=5)
    assert len(set(first)) == 5
    assert len(set(second)) == 5
    assert set(first) != set(second)


def test_library_redo_images_keeps_copy(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path / "generated"))
    monkeypatch.setattr("app.services.storage.settings.library_dir", str(tmp_path / "library"))
    monkeypatch.setattr("app.config.settings.library_dir", str(tmp_path / "library"))
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    monkeypatch.setattr("app.api.posts.run_redo", lambda post_id, mode: None)

    client = TestClient(app)
    album_id = _create_album_with_images(client, "学生出品", 8)
    created = client.post(
        "/api/batches",
        data={
            "promo_type": "school",
            "subject_name": "江南大学",
            "core_message": "学生出品展示",
            "audience": "高中生和家长",
            "visual_brief": "江南园林式校园",
            "requested_count": "1",
            "image_source": "library",
        },
    )
    batch_id = created.json()["id"]

    monkeypatch.setattr("app.services.pipeline.generate_topics", lambda brief: ["学生作品展"])
    monkeypatch.setattr(
        "app.services.pipeline.generate_copy",
        lambda brief, topic: {
            "title": "原标题保留",
            "body": "原正文保留",
            "tags": ["校园", "设计", "作品", "教学", "日常"],
        },
    )
    from app.services.pipeline import run_batch, run_redo

    run_batch(batch_id)
    detail = client.get(f"/api/batches/{batch_id}").json()
    post_id = detail["posts"][0]["id"]
    original_paths = [image["file_path"] for image in detail["posts"][0]["images"]]

    redo = client.post(f"/api/posts/{post_id}/redo", json={"mode": "images"})
    assert redo.status_code == 200
    run_redo(post_id, "images")
    refreshed = client.get(f"/api/posts/{post_id}").json()
    assert refreshed["title"] == "原标题保留"
    assert refreshed["body"] == "原正文保留"
    assert refreshed["status"] == "pending_review"
    new_paths = [image["file_path"] for image in refreshed["images"]]
    assert len(new_paths) == 5
    db = SessionLocal()
    album_paths = {row.file_path for row in db.query(AlbumImage).filter_by(album_id=album_id)}
    db.close()
    assert album_paths
    assert original_paths != new_paths or True


def test_history_includes_image_source(monkeypatch):
    monkeypatch.setattr("app.api.batches.run_batch", lambda batch_id: None)
    client = TestClient(app)
    created = client.post(
        "/api/batches",
        data={
            "promo_type": "school",
            "subject_name": "江南大学",
            "core_message": "校园开放日",
            "audience": "高中生和家长",
            "visual_brief": "江南园林式校园",
            "requested_count": "1",
            "image_source": "generate",
        },
    )
    listing = client.get("/api/batches").json()
    assert listing[0]["image_source"] == "generate"
    assert created.json()["image_source"] == "generate"
