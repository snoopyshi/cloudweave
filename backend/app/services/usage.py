from contextlib import contextmanager
from contextvars import ContextVar

from app.models import UsageRecord, utcnow

ZERO_USAGE = {
    "text_calls": 0,
    "input_tokens": 0,
    "output_tokens": 0,
    "image_count": 0,
    "reference_image_count": 0,
}

_usage_context: ContextVar[dict | None] = ContextVar("usage_context", default=None)


def current_usage_context() -> dict | None:
    return _usage_context.get()


@contextmanager
def usage_scope(*, batch_id: int, call_type: str, post_id: int | None = None, is_redo: bool = False):
    token = _usage_context.set(
        {
            "batch_id": batch_id,
            "post_id": post_id,
            "call_type": call_type,
            "is_redo": is_redo,
        }
    )
    try:
        yield
    finally:
        _usage_context.reset(token)


def _as_int(value) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def extract_token_usage(result) -> tuple[int, int]:
    usage = getattr(result, "usage", None)
    if usage is None and isinstance(result, dict):
        usage = result.get("usage")
    if usage is None:
        return 0, 0
    if isinstance(usage, dict):
        input_tokens = usage.get("prompt_tokens", usage.get("input_tokens", 0))
        output_tokens = usage.get("completion_tokens", usage.get("output_tokens", 0))
        return _as_int(input_tokens), _as_int(output_tokens)
    input_tokens = getattr(usage, "prompt_tokens", getattr(usage, "input_tokens", 0))
    output_tokens = getattr(usage, "completion_tokens", getattr(usage, "output_tokens", 0))
    return _as_int(input_tokens), _as_int(output_tokens)


def record_usage(
    db,
    *,
    batch_id: int,
    post_id: int | None,
    call_type: str,
    is_redo: bool,
    model_name: str,
    input_tokens: int,
    output_tokens: int,
    image_count: int,
    reference_image_count: int,
    success: bool,
) -> None:
    try:
        db.add(
            UsageRecord(
                batch_id=batch_id,
                post_id=post_id,
                call_type=call_type,
                is_redo=is_redo,
                model_name=model_name or "",
                input_tokens=_as_int(input_tokens),
                output_tokens=_as_int(output_tokens),
                image_count=_as_int(image_count),
                reference_image_count=_as_int(reference_image_count),
                success=success,
                created_at=utcnow(),
            )
        )
        db.flush()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass


def persist_call_usage(
    *,
    model_name: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    image_count: int = 0,
    reference_image_count: int = 0,
    success: bool = True,
) -> None:
    context = current_usage_context()
    if not context:
        return
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        record_usage(
            db,
            batch_id=context["batch_id"],
            post_id=context.get("post_id"),
            call_type=context["call_type"],
            is_redo=bool(context.get("is_redo")),
            model_name=model_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            image_count=image_count,
            reference_image_count=reference_image_count,
            success=success,
        )
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass
    finally:
        db.close()


def _summarize(rows: list[UsageRecord]) -> dict:
    summary = dict(ZERO_USAGE)
    for row in rows:
        if row.call_type in {"topics", "copy"}:
            summary["text_calls"] += 1
        summary["input_tokens"] += row.input_tokens or 0
        summary["output_tokens"] += row.output_tokens or 0
        summary["image_count"] += row.image_count or 0
        summary["reference_image_count"] += row.reference_image_count or 0
    return summary


def summarize_batch_usage(db, batch_id: int) -> dict:
    rows = db.query(UsageRecord).filter_by(batch_id=batch_id).all()
    return _summarize(rows)


def summarize_post_usage(db, post_id: int) -> dict:
    rows = db.query(UsageRecord).filter_by(post_id=post_id).all()
    return _summarize(rows)
