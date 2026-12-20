from app.config import settings

ALLOWED_TYPES = {"product", "brand", "school", "topic"}

FIELD_LABELS = {
    "product": {
        "subject_name": "产品名称",
        "core_message": "核心卖点",
        "audience": "目标人群",
        "visual_brief": "产品外观说明",
    },
    "brand": {
        "subject_name": "品牌名称",
        "core_message": "品牌主张",
        "audience": "目标人群",
        "visual_brief": "品牌视觉说明",
    },
    "school": {
        "subject_name": "学校或机构名称",
        "core_message": "核心信息",
        "audience": "目标人群",
        "visual_brief": "视觉主体说明",
    },
    "topic": {
        "subject_name": "主题名称",
        "core_message": "核心信息",
        "audience": "目标人群",
        "visual_brief": "视觉说明",
    },
}


def validate_brief(payload: dict) -> dict:
    promo_type = (payload.get("promo_type") or "").strip()
    if promo_type not in ALLOWED_TYPES:
        raise ValueError("宣传类型无效")
    labels = FIELD_LABELS[promo_type]
    cleaned = {"promo_type": promo_type}
    for key, label in labels.items():
        value = (payload.get(key) or "").strip()
        if not value:
            if key == "visual_brief" and promo_type == "product":
                raise ValueError("产品外观说明不能为空")
            raise ValueError(f"{label}不能为空")
        cleaned[key] = value
    count = int(payload.get("requested_count") or 0)
    if count < 1 or count > settings.max_batch_size:
        raise ValueError("本批生成条数必须在 1 到 20 之间")
    cleaned["requested_count"] = count
    return cleaned
