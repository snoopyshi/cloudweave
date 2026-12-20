from io import BytesIO
from PIL import Image
from app.ai.images import generate_post_images

def _png_bytes():
    image = Image.new("RGB", (1024, 1792), "white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()

def test_generate_cover_and_four_cards(monkeypatch, tmp_path):
    monkeypatch.setattr("app.ai.images.generate_image", lambda prompt, refs: _png_bytes())
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path))
    images = generate_post_images(
        {"promo_type": "brand", "subject_name": "织云", "visual_brief": "深色底暖纸色"},
        "内容工厂是什么",
        {"title": "内容工厂是什么", "body": "正文", "tags": ["织云"]},
        1,
        9,
        [],
    )
    assert [item["kind"] for item in images] == ["cover", "card", "card", "card", "card"]
    saved = Image.open(images[0]["file_path"])
    assert saved.size == (1242, 1660)
