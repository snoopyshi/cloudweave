import io
import re
import zipfile
from pathlib import Path


def build_markdown(posts: list[dict]) -> str:
    chunks = []
    for post in posts:
        tags = " ".join(f"#{tag}" for tag in post["tags"])
        chunks.append(f"# {post['title']}\n\n{post['body']}\n\n{tags}\n")
    return "\n".join(chunks)


def _safe_folder_name(title: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", "_", title).strip() or "untitled"
    return cleaned[:40]


def _split_tags(tags) -> list[str]:
    if isinstance(tags, list):
        return tags
    return [item for item in (tags or "").split(",") if item]


def post_export_payload(post) -> dict:
    return {
        "title": post.title,
        "body": post.body,
        "tags": _split_tags(post.tags),
        "images": sorted(post.images, key=lambda item: item.sort_order),
    }


def build_post_zip(post) -> bytes:
    payload = post_export_payload(post)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("copy.md", build_markdown([payload]))
        for image in payload["images"]:
            path = Path(image.file_path)
            if not path.exists():
                continue
            if image.kind == "cover":
                archive.write(path, "cover.png")
            else:
                archive.write(path, f"card-{image.sort_order}.png")
    return buffer.getvalue()


def build_batch_zip(batch_id: int, posts: list) -> bytes:
    approved = [post for post in posts if post.status == "approved"]
    buffer = io.BytesIO()
    prefix = f"batch-{batch_id}"
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        markdown = build_markdown([post_export_payload(post) for post in approved])
        archive.writestr(f"{prefix}/copy.md", markdown)
        for index, post in enumerate(approved, start=1):
            folder = f"{prefix}/{index:02d}-{_safe_folder_name(post.title)}"
            for image in sorted(post.images, key=lambda item: item.sort_order):
                path = Path(image.file_path)
                if not path.exists():
                    continue
                if image.kind == "cover":
                    archive.write(path, f"{folder}/cover.png")
                else:
                    archive.write(path, f"{folder}/card-{image.sort_order}.png")
    return buffer.getvalue()
