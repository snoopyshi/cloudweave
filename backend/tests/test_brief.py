import pytest
from app.services.brief import validate_brief

def test_product_brief_requires_visual():
    with pytest.raises(ValueError, match="产品外观说明"):
        validate_brief({
            "promo_type": "product",
            "subject_name": "秋冬保湿面霜",
            "core_message": "修护屏障",
            "audience": "上班族",
            "visual_brief": "",
            "requested_count": 8,
        })

def test_school_brief_does_not_require_product_fields():
    result = validate_brief({
        "promo_type": "school",
        "subject_name": "江南大学",
        "core_message": "设计学科实力",
        "audience": "高中生和家长",
        "visual_brief": "江南园林式校园",
        "requested_count": 3,
    })
    assert result["promo_type"] == "school"
