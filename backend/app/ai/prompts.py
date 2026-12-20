PROMO_LABELS = {
    "product": "产品宣传",
    "brand": "品牌宣传",
    "school": "学校或机构宣传",
    "topic": "其他主题",
}


def promo_label(promo_type: str) -> str:
    return PROMO_LABELS.get(promo_type, promo_type)


def topics_prompt(brief: dict) -> str:
    return (
        f"宣传类型:{brief['promo_type']}（{promo_label(brief['promo_type'])}）\n"
        f"对象:{brief['subject_name']}\n"
        f"核心信息:{brief['core_message']}\n"
        f"受众:{brief['audience']}\n"
        f"视觉说明:{brief.get('visual_brief', '')}\n"
        f"请给出{brief['requested_count']}个互不重复的小红书选题。"
        "同一批次围绕同一需求，但选题彼此区分，避免同质。"
        "品牌、学校、其他主题不要写成卖货帖，围绕该对象的信息、场景和受众。"
        '只返回 JSON: {"topics":["..."]}'
    )


def copy_prompt(brief: dict, topic: str) -> str:
    return (
        f"为小红书写一条帖子。类型:{brief['promo_type']}（{promo_label(brief['promo_type'])}） "
        f"对象:{brief['subject_name']} 选题:{topic} 核心信息:{brief['core_message']} "
        f"受众:{brief['audience']} 视觉说明:{brief.get('visual_brief', '')}。"
        "标题不超过20字，正文不超过1000字，标签5到8个。"
        "品牌、学校或机构、其他主题不要写成卖货帖。"
        '只返回 JSON: {"title":"","body":"","tags":["..."]}'
    )


def image_prompt(brief: dict, topic: str, copy: dict, kind: str, order: int) -> str:
    slot = "封面" if kind == "cover" else f"第{order}张图文卡片"
    return (
        f"小红书{slot}，3:4竖图。类型:{brief['promo_type']}（{promo_label(brief['promo_type'])}） "
        f"对象:{brief['subject_name']} 视觉:{brief['visual_brief']} 选题:{topic} "
        f"标题:{copy['title']}。"
        "画面主体必须符合该批次的宣传类型、名称和视觉说明，"
        "约束主体长相、标识、颜色、场景和形态。"
        "未提供参考图时也不得换成无关主体或无关场景。"
        "品牌、学校或机构、其他主题的配图围绕该对象本身，不要出现不存在的产品或无关商品。"
    )
