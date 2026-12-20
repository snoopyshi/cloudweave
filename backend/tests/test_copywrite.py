from app.ai.copywrite import generate_copy

def test_generate_copy_enforces_limits(monkeypatch):
    monkeypatch.setattr(
        "app.ai.copywrite.complete_json",
        lambda prompt: {
            "title": "换季面霜别乱涂厚薄一次讲清",
            "body": "薄涂多次比一次糊厚更稳。",
            "tags": ["秋冬保湿", "屏障修护", "敏感肌", "面霜用法", "换季护肤"],
        },
    )
    result = generate_copy({"promo_type": "product", "subject_name": "面霜", "core_message": "修护", "audience": "上班族", "visual_brief": "白瓶"}, "厚涂还是薄涂")
    assert len(result["title"]) <= 20
    assert 5 <= len(result["tags"]) <= 8
