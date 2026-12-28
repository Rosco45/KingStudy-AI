"""Main API router aggregating all feature routers."""

from fastapi import APIRouter

from app.api import (
    auth,
    backup,
    chat,
    documents,
    exams,
    flashcards,
    health,
    quizzes,
    settings,
    statistics,
    subjects,
    summaries,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(health.router)
api_router.include_router(settings.router)
api_router.include_router(subjects.router)
api_router.include_router(documents.router)
api_router.include_router(flashcards.router)
api_router.include_router(quizzes.router)
api_router.include_router(summaries.router)
api_router.include_router(exams.router)
api_router.include_router(chat.router)
api_router.include_router(statistics.router)
api_router.include_router(backup.router)
