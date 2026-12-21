from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect

from app.api.albums import router as albums_router
from app.api.batches import router as batches_router
from app.api.files import router as files_router
from app.api.posts import router as posts_router
from app.db import Base, engine
from app import models  # noqa: F401


def ensure_cw_tables() -> None:
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name.startswith("cw_") and table.name not in existing:
            table.create(bind=engine)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_cw_tables()
    yield


app = FastAPI(title="cloudweave", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(batches_router)
app.include_router(posts_router)
app.include_router(files_router)
app.include_router(albums_router)


@app.get("/api/health")
def health():
    return {"status": "ok", "name": "cloudweave"}
