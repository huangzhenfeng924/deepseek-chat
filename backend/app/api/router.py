from fastapi import APIRouter

from app.api import config

api_router = APIRouter(prefix="/api")
api_router.include_router(config.router)
