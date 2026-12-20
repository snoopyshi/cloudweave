from io import BytesIO

from PIL import Image

from app.ai.client import generate_image
from app.ai.prompts import image_prompt
from app.services.storage import save_generated

TARGET_SIZE = (1242, 1660)


def _normalize(raw: bytes) -> bytes:
    image = Image.open(BytesIO(raw)).convert("RGB")
    image = image.resize(TARGET_SIZE)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_post_images(brief, topic, copy, batch_id, post_id, reference_paths):
    results = []
    slots = [("cover", 0, "cover.png")] + [("card", i, f"card-{i}.png") for i in range(1, 5)]
    for kind, order, name in slots:
        prompt = image_prompt(brief, topic, copy, kind, order)
        raw = generate_image(prompt, reference_paths)
        path = save_generated(batch_id, post_id, name, _normalize(raw))
        results.append({"kind": kind, "sort_order": order, "file_path": path})
    return results
