from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    yandex_weather_api_key: str


@lru_cache
def get_settings() -> Settings:
    """Возвращает закэшированный экземпляр настроек (читается .env при первом вызове)."""
    return Settings()
