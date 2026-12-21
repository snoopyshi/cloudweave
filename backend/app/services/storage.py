from pathlib import Path

from app.config import settings


def _safe_name(filename: str) -> str:
    name = Path(filename).name.strip() or "file"
    return name.replace("\x00", "")


def save_upload(batch_id: int, filename: str, content: bytes) -> str:
    folder = Path(settings.upload_dir) / f"batch-{batch_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / _safe_name(filename)
    path.write_bytes(content)
    return str(path)


def save_generated(batch_id: int, post_id: int, name: str, content: bytes) -> str:
    folder = Path(settings.generated_dir) / f"batch-{batch_id}" / f"post-{post_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / _safe_name(name)
    path.write_bytes(content)
    return str(path)


def save_library(album_id: int, filename: str, content: bytes) -> str:
    folder = Path(settings.library_dir) / f"album-{album_id}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / _safe_name(filename)
    path.write_bytes(content)
    return str(path)
