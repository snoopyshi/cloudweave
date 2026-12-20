from app.ai.topics import generate_topics

def test_generate_topics_returns_requested_count(monkeypatch):
    monkeypatch.setattr(
        "app.ai.topics.complete_json",
        lambda prompt: {"topics": ["校园一日", "工作室日常", "作品展"]},
    )
    topics = generate_topics({
        "promo_type": "school",
        "subject_name": "江南大学",
        "core_message": "设计学科实力",
        "audience": "高中生和家长",
        "visual_brief": "江南园林式校园",
        "requested_count": 3,
    })
    assert topics == ["校园一日", "工作室日常", "作品展"]
