from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import Batch, Post, Topic, UsageRecord
from app.services.usage import (
    ZERO_USAGE,
    record_usage,
    summarize_batch_usage,
    summarize_post_usage,
    usage_scope,
)


def _seed_batch_with_post():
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
    db.commit()
    ids = (batch.id, post.id)
    db.close()
    return ids


def test_usage_tables_use_cw_prefix():
    from sqlalchemy import inspect

    from app.db import engine

    tables = set(inspect(engine).get_table_names())
    assert "cw_usage_record" in tables
    assert "sns_user" not in tables


def test_batch_total_includes_topics_and_posts_exclude_topics():
    batch_id, post_id = _seed_batch_with_post()
    db = SessionLocal()
    record_usage(
        db,
        batch_id=batch_id,
        post_id=None,
        call_type="topics",
        is_redo=False,
        model_name="text-model",
        input_tokens=100,
        output_tokens=40,
        image_count=0,
        reference_image_count=0,
        success=True,
    )
    record_usage(
        db,
        batch_id=batch_id,
        post_id=post_id,
        call_type="copy",
        is_redo=False,
        model_name="text-model",
        input_tokens=200,
        output_tokens=80,
        image_count=0,
        reference_image_count=0,
        success=True,
    )
    record_usage(
        db,
        batch_id=batch_id,
        post_id=post_id,
        call_type="image",
        is_redo=False,
        model_name="image-model",
        input_tokens=0,
        output_tokens=0,
        image_count=1,
        reference_image_count=2,
        success=True,
    )
    db.commit()
    batch_usage = summarize_batch_usage(db, batch_id)
    post_usage = summarize_post_usage(db, post_id)
    db.close()

    assert batch_usage["text_calls"] == 2
    assert batch_usage["input_tokens"] == 300
    assert batch_usage["output_tokens"] == 120
    assert batch_usage["image_count"] == 1
    assert batch_usage["reference_image_count"] == 2
    assert post_usage["text_calls"] == 1
    assert post_usage["input_tokens"] == 200
    assert post_usage["output_tokens"] == 80
    assert post_usage["image_count"] == 1
    assert post_usage["reference_image_count"] == 2


def test_old_batch_without_usage_shows_zero():
    batch_id, post_id = _seed_batch_with_post()
    db = SessionLocal()
    assert summarize_batch_usage(db, batch_id) == ZERO_USAGE
    assert summarize_post_usage(db, post_id) == ZERO_USAGE
    db.close()

    client = TestClient(app)
    listing = client.get("/api/batches").json()
    assert listing[0]["usage"] == ZERO_USAGE
    detail = client.get(f"/api/batches/{batch_id}").json()
    assert detail["usage"] == ZERO_USAGE
    assert detail["posts"][0]["usage"] == ZERO_USAGE


def test_failed_call_with_usage_is_counted():
    batch_id, post_id = _seed_batch_with_post()
    db = SessionLocal()
    record_usage(
        db,
        batch_id=batch_id,
        post_id=post_id,
        call_type="copy",
        is_redo=False,
        model_name="text-model",
        input_tokens=50,
        output_tokens=10,
        image_count=0,
        reference_image_count=0,
        success=False,
    )
    db.commit()
    usage = summarize_post_usage(db, post_id)
    db.close()
    assert usage["text_calls"] == 1
    assert usage["input_tokens"] == 50
    assert usage["output_tokens"] == 10


def test_record_usage_failure_does_not_raise(monkeypatch):
    batch_id, _post_id = _seed_batch_with_post()
    db = SessionLocal()

    def boom(*_args, **_kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr("app.services.usage.UsageRecord", boom)
    record_usage(
        db,
        batch_id=batch_id,
        post_id=None,
        call_type="topics",
        is_redo=False,
        model_name="text-model",
        input_tokens=1,
        output_tokens=1,
        image_count=0,
        reference_image_count=0,
        success=True,
    )
    db.close()


def test_complete_json_records_tokens_immediately(monkeypatch):
    batch_id, post_id = _seed_batch_with_post()

    def fake_completion(**kwargs):
        class Usage:
            prompt_tokens = 120
            completion_tokens = 30

        class Choice:
            class Message:
                content = '{"title":"标题","body":"正文","tags":["a","b","c","d","e"]}'

            message = Message()

        class Result:
            choices = [Choice()]
            usage = Usage()

        return Result()

    monkeypatch.setattr("app.ai.client.completion", fake_completion)
    from app.ai.client import complete_json

    with usage_scope(batch_id=batch_id, post_id=post_id, call_type="copy", is_redo=False):
        complete_json("写文案")

    db = SessionLocal()
    rows = db.query(UsageRecord).filter_by(batch_id=batch_id).all()
    db.close()
    assert len(rows) == 1
    assert rows[0].call_type == "copy"
    assert rows[0].input_tokens == 120
    assert rows[0].output_tokens == 30
    assert rows[0].success is True


def test_failed_complete_json_without_usage_records_zero(monkeypatch):
    batch_id, post_id = _seed_batch_with_post()

    def fake_completion(**kwargs):
        raise RuntimeError("model timeout")

    monkeypatch.setattr("app.ai.client.completion", fake_completion)
    from app.ai.client import complete_json

    with usage_scope(batch_id=batch_id, post_id=post_id, call_type="copy", is_redo=True):
        try:
            complete_json("写文案")
        except RuntimeError:
            pass

    db = SessionLocal()
    row = db.query(UsageRecord).filter_by(batch_id=batch_id).one()
    db.close()
    assert row.success is False
    assert row.is_redo is True
    assert row.input_tokens == 0
    assert row.output_tokens == 0


def test_generate_image_records_image_and_reference_counts(monkeypatch, tmp_path):
    import base64

    batch_id, post_id = _seed_batch_with_post()
    ref = tmp_path / "ref.png"
    ref.write_bytes(b"ref-bytes")

    def fake_image_generation(**kwargs):
        class Item:
            b64_json = base64.b64encode(b"png-out").decode("ascii")

        class Result:
            data = [Item()]

        return Result()

    monkeypatch.setattr("app.ai.client.image_generation", fake_image_generation)
    from app.ai.client import generate_image

    with usage_scope(batch_id=batch_id, post_id=post_id, call_type="image", is_redo=False):
        generate_image("封面", [str(ref)])

    db = SessionLocal()
    row = db.query(UsageRecord).filter_by(batch_id=batch_id).one()
    db.close()
    assert row.call_type == "image"
    assert row.image_count == 1
    assert row.reference_image_count == 1
    assert row.success is True


def test_redo_adds_usage_without_removing_old_records():
    batch_id, post_id = _seed_batch_with_post()
    db = SessionLocal()
    record_usage(
        db,
        batch_id=batch_id,
        post_id=post_id,
        call_type="copy",
        is_redo=False,
        model_name="text-model",
        input_tokens=10,
        output_tokens=4,
        image_count=0,
        reference_image_count=0,
        success=True,
    )
    record_usage(
        db,
        batch_id=batch_id,
        post_id=post_id,
        call_type="copy",
        is_redo=True,
        model_name="text-model",
        input_tokens=12,
        output_tokens=5,
        image_count=0,
        reference_image_count=0,
        success=True,
    )
    db.commit()
    usage = summarize_post_usage(db, post_id)
    rows = db.query(UsageRecord).filter_by(post_id=post_id).all()
    db.close()
    assert len(rows) == 2
    assert usage["text_calls"] == 2
    assert usage["input_tokens"] == 22
    assert usage["output_tokens"] == 9


def test_pipeline_records_usage_for_topics_copy_and_images(monkeypatch, tmp_path):
    from io import BytesIO

    from PIL import Image

    from app.services.pipeline import run_batch

    def fake_png():
        image = Image.new("RGB", (32, 32), "white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    def fake_completion(**kwargs):
        prompt = kwargs["messages"][0]["content"]

        class Usage:
            prompt_tokens = 11
            completion_tokens = 7

        class Choice:
            class Message:
                content = (
                    '{"topics":["选题甲"]}'
                    if "请给出" in prompt
                    else '{"title":"选题甲","body":"正文内容","tags":["一","二","三","四","五"]}'
                )

            message = Message()

        class Result:
            choices = [Choice()]
            usage = Usage()

        return Result()

    def fake_image_generation(**kwargs):
        import base64

        class Item:
            b64_json = base64.b64encode(fake_png()).decode("ascii")

        class Result:
            data = [Item()]

        return Result()

    monkeypatch.setattr("app.ai.client.completion", fake_completion)
    monkeypatch.setattr("app.ai.client.image_generation", fake_image_generation)
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path))

    db = SessionLocal()
    batch = Batch(
        promo_type="product",
        subject_name="面霜",
        core_message="修护",
        audience="上班族",
        visual_brief="白瓶",
        requested_count=1,
        status="producing",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    batch_id = batch.id
    db.close()

    run_batch(batch_id)

    client = TestClient(app)
    detail = client.get(f"/api/batches/{batch_id}").json()
    assert detail["usage"]["text_calls"] == 2
    assert detail["usage"]["input_tokens"] == 22
    assert detail["usage"]["output_tokens"] == 14
    assert detail["usage"]["image_count"] == 5
    assert detail["posts"][0]["usage"]["text_calls"] == 1
    assert detail["posts"][0]["usage"]["image_count"] == 5
    listing = client.get("/api/batches").json()
    assert listing[0]["usage"]["text_calls"] == 2
