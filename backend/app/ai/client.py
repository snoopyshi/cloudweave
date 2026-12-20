import base64
import json
from pathlib import Path

from litellm import completion, image_generation

from app.config import settings


def _auth_kwargs() -> dict:
    kwargs = {}
    if settings.litellm_api_key:
        kwargs["api_key"] = settings.litellm_api_key
    if settings.litellm_api_base:
        kwargs["api_base"] = settings.litellm_api_base
    return kwargs


def _parse_json_content(content: str) -> dict:
    text = (content or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return json.loads(text)


def complete_json(prompt: str) -> dict:
    kwargs = {
        "model": settings.text_model,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
    }
    kwargs.update(_auth_kwargs())
    result = completion(**kwargs)
    return _parse_json_content(result.choices[0].message.content)


def generate_image(prompt: str, reference_paths: list[str]) -> bytes:
    full_prompt = prompt
    encoded_refs = []
    for path in reference_paths:
        encoded_refs.append(base64.b64encode(Path(path).read_bytes()).decode("ascii"))
    if encoded_refs:
        full_prompt += "\n必须参照随请求附上的参考图中的主体外观、标识和场景，不得换成无关对象。"
    kwargs = {
        "model": settings.image_model,
        "prompt": full_prompt,
        "size": "1024x1792",
    }
    if encoded_refs:
        kwargs["image"] = encoded_refs
    kwargs.update(_auth_kwargs())
    result = image_generation(**kwargs)
    item = result.data[0]
    b64_json = getattr(item, "b64_json", None)
    if b64_json:
        return base64.b64decode(b64_json)
    url = getattr(item, "url", None)
    if url:
        import httpx

        response = httpx.get(url, timeout=60)
        response.raise_for_status()
        return response.content
    raise ValueError("图片模型未返回可用图像数据")
