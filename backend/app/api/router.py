from fastapi import APIRouter

from app.api import auth, config

api_router = APIRouter(prefix="/api")
api_router.include_router(config.router)
api_router.include_router(auth.router)
