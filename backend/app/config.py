from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")
    database_url: str = "sqlite+pysqlite:///:memory:"
    text_model: str = "openai/gpt-4o-mini"
    image_model: str = "openai/dall-e-3"
    litellm_api_key: str = ""
    litellm_api_base: str = ""
    upload_dir: str = "../data/uploads"
    generated_dir: str = "../data/generated"
    max_batch_size: int = 20


settings = Settings()
