import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent / ".tmp"
ROOT.mkdir(exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{ROOT / 'cloudweave-test.db'}"
os.environ["UPLOAD_DIR"] = str(ROOT / "uploads")
os.environ["GENERATED_DIR"] = str(ROOT / "generated")
os.environ["LIBRARY_DIR"] = str(ROOT / "library")
os.environ.setdefault("TEXT_MODEL", "openai/gpt-4o-mini")
os.environ.setdefault("IMAGE_MODEL", "openai/dall-e-3")


@pytest.fixture(autouse=True)
def prepare_storage_and_tables():
    from app.db import Base, engine
    from app.main import ensure_cw_tables
    from app import models  # noqa: F401

    Path(os.environ["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(os.environ["GENERATED_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(os.environ["LIBRARY_DIR"]).mkdir(parents=True, exist_ok=True)
    Base.metadata.drop_all(engine)
    ensure_cw_tables()
    yield
