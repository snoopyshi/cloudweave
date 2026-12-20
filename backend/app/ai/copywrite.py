from app.ai.client import complete_json
from app.ai.prompts import copy_prompt


def generate_copy(brief: dict, topic: str) -> dict:
    data = complete_json(copy_prompt(brief, topic))
    title = data["title"].strip()
    body = data["body"].strip()
    tags = [str(tag).lstrip("#").strip() for tag in data["tags"] if str(tag).strip()]
    if not title or len(title) > 20:
        raise ValueError("标题不符合字数限制")
    if not body or len(body) > 1000:
        raise ValueError("正文不符合字数限制")
    if not 5 <= len(tags) <= 8:
        raise ValueError("话题标签数量必须在 5 到 8 个")
    return {"title": title, "body": body, "tags": tags}
