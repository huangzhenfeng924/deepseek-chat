from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter()


@router.get("/config")
async def get_public_config(settings: Settings = Depends(get_settings)):
    return {
        "provider": settings.effective_provider,
        "models": [
            {"id": "flash", "label": "flash"},
            {"id": "v4_pro", "label": "v4 Pro"},
        ],
    }
