from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "mysql+asyncmy://chat:chat@localhost:3306/deepseek_chat"
    JWT_SECRET: str
    JWT_EXPIRE_MINUTES: int = 10080
    LLM_PROVIDER: Literal["auto", "deepseek", "mock"] = "auto"
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL_FLASH: str = "deepseek-chat"
    DEEPSEEK_MODEL_V4_PRO: str = "deepseek-reasoner"
    SEARCH_PROVIDER: Literal["auto", "duckduckgo", "mock"] = "auto"
    SEARCH_MAX_RESULTS: int = 5
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def effective_provider(self) -> Literal["deepseek", "mock"]:
        if self.LLM_PROVIDER == "mock":
            return "mock"
        if self.LLM_PROVIDER == "deepseek":
            return "deepseek"
        return "deepseek" if self.DEEPSEEK_API_KEY else "mock"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
