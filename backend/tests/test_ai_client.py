import base64
from pathlib import Path

from app.ai.client import complete_json, generate_image

def test_complete_json_parses_object(monkeypatch):
    def fake_completion(**kwargs):
        class Choice:
            class Message:
                content = '{"topics":["选题一"]}'
            message = Message()
        class Result:
            choices = [Choice()]
        return Result()
    monkeypatch.setattr("app.ai.client.completion", fake_completion)
    assert complete_json("拆题") == {"topics": ["选题一"]}


def test_generate_image_sends_reference_base64(monkeypatch, tmp_path):
    ref = tmp_path / "ref.png"
    ref.write_bytes(b"ref-bytes")
    captured = {}

    def fake_image_generation(**kwargs):
        captured.update(kwargs)

        class Item:
            b64_json = base64.b64encode(b"png-out").decode("ascii")

        class Result:
            data = [Item()]

        return Result()

    monkeypatch.setattr("app.ai.client.image_generation", fake_image_generation)
    monkeypatch.setattr("app.ai.client.settings.image_model", "volcengine/doubao-seedream-5-5-261028")
    output = generate_image("封面", [str(ref)])
    assert output == b"png-out"
    assert captured["image"] == [f"data:image/png;base64,{base64.b64encode(b'ref-bytes').decode('ascii')}"]
    assert captured["watermark"] is False
    assert captured["size"] == "1242x1660"
    assert "参考图" in captured["prompt"]


def test_complete_json_skips_response_format_for_volcengine(monkeypatch):
    captured = {}

    def fake_completion(**kwargs):
        captured.update(kwargs)

        class Choice:
            class Message:
                content = '{"topics":["选题一"]}'
            message = Message()

        class Result:
            choices = [Choice()]

        return Result()

    monkeypatch.setattr("app.ai.client.completion", fake_completion)
    monkeypatch.setattr("app.ai.client.settings.text_model", "volcengine/doubao-seed-2-1-pro-260628")
    assert complete_json("拆题") == {"topics": ["选题一"]}
    assert "response_format" not in captured
