from fastapi import Depends

from app.core.config import Settings, get_settings
from app.providers.base import ChatProvider
from app.providers.deepseek import DeepSeekProvider
from app.providers.mock import MockProvider


def create_chat_provider(settings: Settings) -> ChatProvider:
    if settings.effective_provider == "deepseek":
        return DeepSeekProvider(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
            model_flash=settings.DEEPSEEK_MODEL_FLASH,
            model_v4_pro=settings.DEEPSEEK_MODEL_V4_PRO,
        )
    return MockProvider()


def get_chat_provider(settings: Settings = Depends(get_settings)) -> ChatProvider:
    return create_chat_provider(settings)
