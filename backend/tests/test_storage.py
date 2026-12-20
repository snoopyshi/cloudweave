from pathlib import Path
from app.services.storage import save_generated

def test_save_generated_writes_png(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.storage.settings.generated_dir", str(tmp_path))
    path = save_generated(1, 2, "cover.png", b"png-bytes")
    assert Path(path).read_bytes() == b"png-bytes"
    assert "batch-1/post-2/cover.png" in path.replace("\\", "/")
