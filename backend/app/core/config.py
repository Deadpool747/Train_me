from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Train Me API"
    environment: str = "dev"
    debug: bool = True
    api_prefix: str = "/api/v1"

    database_url: str = "sqlite+aiosqlite:///./trainme_v2.db"
    redis_url: str = "redis://localhost:6379/0"

    auth_secret_key: str = "change-this-in-production"
    auth_token_expiry_minutes: int = 720

    llm_provider: str = "huggingface"
    hf_api_key: str = ""
    hf_model: str = "HuggingFaceH4/zephyr-7b-beta"
    hf_base_url: str = "https://router.huggingface.co/v1"
    hf_timeout_seconds: int = 35
    hf_cache_ttl_seconds: int = 900
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    seed_on_startup: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
