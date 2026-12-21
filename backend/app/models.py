from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Batch(Base):
    __tablename__ = "cw_batch"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    promo_type: Mapped[str] = mapped_column(String(32))
    subject_name: Mapped[str] = mapped_column(String(128))
    core_message: Mapped[str] = mapped_column(Text)
    audience: Mapped[str] = mapped_column(Text)
    visual_brief: Mapped[str] = mapped_column(Text)
    requested_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="producing")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    references: Mapped[list["ReferenceImage"]] = relationship(back_populates="batch")
    topics: Mapped[list["Topic"]] = relationship(back_populates="batch")
    posts: Mapped[list["Post"]] = relationship(back_populates="batch")


class ReferenceImage(Base):
    __tablename__ = "cw_reference_image"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    file_path: Mapped[str] = mapped_column(String(512))
    original_name: Mapped[str] = mapped_column(String(255))
    batch: Mapped["Batch"] = relationship(back_populates="references")


class Topic(Base):
    __tablename__ = "cw_topic"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    sort_order: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(128))
    batch: Mapped["Batch"] = relationship(back_populates="topics")


class Post(Base):
    __tablename__ = "cw_post"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    topic_id: Mapped[int] = mapped_column(ForeignKey("cw_topic.id"))
    title: Mapped[str] = mapped_column(String(64), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="generating")
    error_message: Mapped[str] = mapped_column(Text, default="")
    batch: Mapped["Batch"] = relationship(back_populates="posts")
    topic: Mapped["Topic"] = relationship()
    images: Mapped[list["PostImage"]] = relationship(back_populates="post")
    revisions: Mapped[list["PostRevision"]] = relationship(back_populates="post")


class PostImage(Base):
    __tablename__ = "cw_post_image"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("cw_post.id"))
    kind: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer)
    file_path: Mapped[str] = mapped_column(String(512))
    post: Mapped["Post"] = relationship(back_populates="images")


class PostRevision(Base):
    __tablename__ = "cw_post_revision"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("cw_post.id"))
    title: Mapped[str] = mapped_column(String(64))
    body: Mapped[str] = mapped_column(Text)
    tags: Mapped[str] = mapped_column(Text)
    image_snapshot: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    post: Mapped["Post"] = relationship(back_populates="revisions")


class UsageRecord(Base):
    __tablename__ = "cw_usage_record"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"))
    post_id: Mapped[int | None] = mapped_column(ForeignKey("cw_post.id"), nullable=True)
    call_type: Mapped[str] = mapped_column(String(16))
    is_redo: Mapped[bool] = mapped_column(Boolean, default=False)
    model_name: Mapped[str] = mapped_column(String(128), default="")
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    image_count: Mapped[int] = mapped_column(Integer, default=0)
    reference_image_count: Mapped[int] = mapped_column(Integer, default=0)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Album(Base):
    __tablename__ = "cw_album"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    images: Mapped[list["AlbumImage"]] = relationship(back_populates="album")


class AlbumImage(Base):
    __tablename__ = "cw_album_image"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    album_id: Mapped[int] = mapped_column(ForeignKey("cw_album.id"))
    file_path: Mapped[str] = mapped_column(String(512))
    original_name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    album: Mapped["Album"] = relationship(back_populates="images")


class BatchRoute(Base):
    __tablename__ = "cw_batch_route"
    batch_id: Mapped[int] = mapped_column(ForeignKey("cw_batch.id"), primary_key=True)
    image_source: Mapped[str] = mapped_column(String(16), default="generate")
    matched_album_ids: Mapped[str] = mapped_column(Text, default="")
    error_message: Mapped[str] = mapped_column(Text, default="")
