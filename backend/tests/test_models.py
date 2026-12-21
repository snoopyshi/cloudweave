from sqlalchemy import create_engine, inspect
from app.db import Base
from app import models  # noqa: F401

def test_create_cw_tables_only():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    tables = set(inspect(engine).get_table_names())
    assert tables == {
        "cw_batch",
        "cw_reference_image",
        "cw_topic",
        "cw_post",
        "cw_post_image",
        "cw_post_revision",
        "cw_usage_record",
        "cw_album",
        "cw_album_image",
        "cw_batch_route",
    }
    assert "sns_user" not in tables
