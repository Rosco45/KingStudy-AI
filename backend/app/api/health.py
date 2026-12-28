"""Health, AI engine status, and task cancellation endpoints."""

from dataclasses import asdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import DATA_DIR, app_settings
from app.db.database import get_db
from app.db.models import Setting
from app.providers.manager import get_all_providers_status, trigger_cancel
from app.services.document_service import get_installed_ocr_languages, is_tesseract_available

router = APIRouter(tags=["Health & AI Status"])


def _dir_size_bytes(path) -> int:
    total = 0
    if path.exists():
        for f in path.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
    return total


@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    setting = db.query(Setting).first()
    providers = await get_all_providers_status(db)
    active_name = setting.ai_provider if setting else "llamacpp"
    active_status = providers.get(active_name)

    return {
        "status": "ok",
        "app": app_settings.APP_NAME,
        "version": app_settings.APP_VERSION,
        "active_provider": active_name,
        "ai_ready": active_status.available if active_status else False,
        "tesseract_available": is_tesseract_available(),
        "ocr_languages": get_installed_ocr_languages(),
        "storage_bytes": _dir_size_bytes(DATA_DIR),
        "providers": {k: asdict(v) for k, v in providers.items()},
    }


@router.post("/ai/cancel/{task_id}")
async def cancel_generation(task_id: str):
    cancelled = trigger_cancel(task_id)
    return {"cancelled": cancelled, "task_id": task_id}
