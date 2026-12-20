from app.ai.client import complete_json
from app.ai.prompts import topics_prompt


def generate_topics(brief: dict) -> list[str]:
    topics = complete_json(topics_prompt(brief))["topics"]
    cleaned = [str(item).strip() for item in topics if str(item).strip()]
    if len(cleaned) != brief["requested_count"]:
        raise ValueError("选题数量与指定条数不一致")
    if len(set(cleaned)) != len(cleaned):
        raise ValueError("选题存在重复")
    return cleaned
