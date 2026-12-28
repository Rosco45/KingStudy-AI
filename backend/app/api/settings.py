"""Application settings and local AI model discovery endpoints."""

from dataclasses import asdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Setting
from app.providers.llamacpp_provider import LlamaCppProvider
from app.providers.manager import get_all_providers_status
from app.providers.ollama_provider import OllamaProvider
from app.schemas.schemas import SettingOut, SettingUpdate

router = APIRouter(tags=["Settings"])


@router.get("/settings", response_model=SettingOut)
def get_settings(db: Session = Depends(get_db)):
    setting = db.query(Setting).first()
    if not setting:
        setting = Setting(id=1)
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting


@router.put("/settings", response_model=SettingOut)
def update_settings(payload: SettingUpdate, db: Session = Depends(get_db)):
    setting = db.query(Setting).first()
    if not setting:
        setting = Setting(id=1)
        db.add(setting)
        db.commit()
        db.refresh(setting)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(setting, field, value)
    db.commit()
    db.refresh(setting)
    return setting


@router.get("/ollama/models")
async def list_ollama_models(db: Session = Depends(get_db)):
    setting = db.query(Setting).first()
    url = setting.ollama_url if setting else "http://127.0.0.1:11434"
    model = setting.ai_model if setting else "qwen3:4b"
    provider = OllamaProvider(base_url=url, model=model)
    status = await provider.get_status()
    return asdict(status)


@router.get("/ai/gguf-models")
def list_gguf_models():
    return {"models": LlamaCppProvider.scan_local_gguf_models()}


@router.get("/ai/providers")
async def list_all_providers(db: Session = Depends(get_db)):
    providers = await get_all_providers_status(db)
    return {k: asdict(v) for k, v in providers.items()}
