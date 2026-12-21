import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic_settings import BaseSettings, SettingsConfigDict


def load_env_files() -> None:
    merged: dict[str, str] = {}
    for path in (Path(".env"), Path("../.env")):
        if not path.is_file():
            continue
        for key, value in dotenv_values(path).items():
            if value is not None:
                merged[key] = value
    for key, value in merged.items():
        os.environ.setdefault(key, value)
    ark_key = os.environ.get("ARK_API_KEY") or os.environ.get("VOLCENGINE_API_KEY")
    if ark_key:
        os.environ.setdefault("ARK_API_KEY", ark_key)
        os.environ.setdefault("VOLCENGINE_API_KEY", ark_key)


load_env_files()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")
    database_url: str = "sqlite+pysqlite:///:memory:"
    text_model: str = "volcengine/doubao-seed-2-1-pro-260628"
    image_model: str = "volcengine/doubao-seedream-5-5-261028"
    litellm_api_key: str = ""
    litellm_api_base: str = ""
    upload_dir: str = "../data/uploads"
    generated_dir: str = "../data/generated"
    library_dir: str = "../data/library"
    max_batch_size: int = 20


settings = Settings()
