from fastapi import APIRouter

from app.api.routes import auth, chat, health, memory, preferences, privacy, tasks

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(chat.router)
api_router.include_router(health.router)
api_router.include_router(memory.router)
api_router.include_router(tasks.router)
api_router.include_router(preferences.router)
api_router.include_router(privacy.router)
