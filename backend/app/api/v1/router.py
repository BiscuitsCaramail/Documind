from fastapi import APIRouter

from app.api.v1 import auth, chat, documents, health, notifications, tasks, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(documents.router)
api_router.include_router(tasks.router)
api_router.include_router(chat.router)
api_router.include_router(notifications.router)
