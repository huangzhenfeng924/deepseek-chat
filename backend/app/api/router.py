from fastapi import APIRouter

from app.api import auth, chat, config, conversations

api_router = APIRouter(prefix="/api")
api_router.include_router(config.router)
api_router.include_router(auth.router)
api_router.include_router(conversations.router)
api_router.include_router(chat.router)
