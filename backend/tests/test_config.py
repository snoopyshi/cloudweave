from app.config import Settings

def test_settings_defaults(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("TEXT_MODEL", "openai/gpt-4o-mini")
    monkeypatch.setenv("IMAGE_MODEL", "openai/dall-e-3")
    settings = Settings()
    assert settings.database_url.startswith("sqlite")
    assert settings.text_model == "openai/gpt-4o-mini"
    assert settings.image_model == "openai/dall-e-3"
    assert settings.max_batch_size == 20
