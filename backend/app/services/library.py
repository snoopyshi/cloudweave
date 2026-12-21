import re
from pathlib import Path

from app.ai.images import _normalize
from app.models import Album, AlbumImage, BatchRoute
from app.services.storage import save_generated

KEYWORD_SPLIT = re.compile(r"[\s,，、/|]+")


def album_keywords(name: str) -> list[str]:
    cleaned = (name or "").strip()
    if not cleaned:
        return []
    keywords = [cleaned]
    for part in KEYWORD_SPLIT.split(cleaned):
        token = part.strip()
        if token and token not in keywords:
            keywords.append(token)
    return keywords


def match_albums(theme: str, albums: list[dict]) -> list[dict]:
    haystack = theme or ""
    matched = []
    for album in albums:
        keywords = album_keywords(album.get("name") or "")
        if any(keyword and keyword in haystack for keyword in keywords):
            matched.append(album)
    return matched


def pick_library_images(paths: list[str], used_paths: set[str], count: int = 5) -> tuple[list[str], set[str]]:
    unused = [path for path in paths if path not in used_paths]
    chosen: list[str] = []
    for path in unused:
        if path not in chosen:
            chosen.append(path)
        if len(chosen) >= count:
            break
    if len(chosen) < count:
        for path in paths:
            if path not in chosen:
                chosen.append(path)
            if len(chosen) >= count:
                break
    index = 0
    while paths and len(chosen) < count:
        chosen.append(paths[index % len(paths)])
        index += 1
    next_used = set(used_paths)
    next_used.update(chosen)
    return chosen[:count], next_used


def load_album_dicts(db) -> list[dict]:
    albums = db.query(Album).order_by(Album.id.asc()).all()
    return [{"id": album.id, "name": album.name} for album in albums]


def matched_album_image_paths(db, album_ids: list[int]) -> list[str]:
    if not album_ids:
        return []
    rows = (
        db.query(AlbumImage)
        .filter(AlbumImage.album_id.in_(album_ids))
        .order_by(AlbumImage.id.asc())
        .all()
    )
    return [row.file_path for row in rows if row.file_path and Path(row.file_path).is_file()]


def compose_library_post_images(source_paths: list[str], batch_id: int, post_id: int) -> list[dict]:
    slots = [("cover", 0, "cover.png")] + [("card", i, f"card-{i}.png") for i in range(1, 5)]
    results = []
    for (kind, order, name), source in zip(slots, source_paths):
        raw = Path(source).read_bytes()
        path = save_generated(batch_id, post_id, name, _normalize(raw))
        results.append({"kind": kind, "sort_order": order, "file_path": path})
    return results


def get_or_create_route(db, batch_id: int, image_source: str = "generate") -> BatchRoute:
    route = db.get(BatchRoute, batch_id)
    if route is None:
        route = BatchRoute(batch_id=batch_id, image_source=image_source, matched_album_ids="", error_message="")
        db.add(route)
        db.flush()
    return route


def route_image_source(db, batch_id: int) -> str:
    route = db.get(BatchRoute, batch_id)
    if route is None:
        return "generate"
    return route.image_source or "generate"


def parse_album_ids(raw: str) -> list[int]:
    ids = []
    for item in (raw or "").split(","):
        item = item.strip()
        if item.isdigit():
            ids.append(int(item))
    return ids
