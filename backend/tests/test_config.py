import os

from app.config import Settings, load_env_files

def test_settings_defaults(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("TEXT_MODEL", "volcengine/doubao-seed-2-1-pro-260628")
    monkeypatch.setenv("IMAGE_MODEL", "volcengine/doubao-seedream-5-5-261028")
    settings = Settings()
    assert settings.database_url.startswith("sqlite")
    assert settings.text_model == "volcengine/doubao-seed-2-1-pro-260628"
    assert settings.image_model == "volcengine/doubao-seedream-5-5-261028"
    assert settings.max_batch_size == 20


def test_load_env_files_exports_ark_key(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("ARK_API_KEY=ark-test-key\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ARK_API_KEY", raising=False)
    monkeypatch.delenv("VOLCENGINE_API_KEY", raising=False)
    load_env_files()
    assert os.environ["ARK_API_KEY"] == "ark-test-key"
    assert os.environ["VOLCENGINE_API_KEY"] == "ark-test-key"
