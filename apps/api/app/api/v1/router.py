from fastapi import APIRouter

from app.api.v1.endpoints import chat, conversations, health, resumes

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(resumes.router)
api_router.include_router(conversations.router)
api_router.include_router(chat.router)
