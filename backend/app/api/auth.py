"""Optional simple access-code authentication for online deployments."""

import hashlib
import hmac
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.config import app_settings

router = APIRouter(prefix="/auth", tags=["Auth"])


def compute_access_token(password: str) -> str:
    return hmac.new(
        password.encode("utf-8"),
        b"kingstudy-ai-session-v1",
        hashlib.sha256,
    ).hexdigest()


def is_valid_token(token: str) -> bool:
    if not app_settings.ACCESS_PASSWORD:
        return True
    expected = compute_access_token(app_settings.ACCESS_PASSWORD)
    return hmac.compare_digest(token, expected)


class LoginRequest(BaseModel):
    password: str


@router.get("/status")
def auth_status():
    return {"auth_required": bool(app_settings.ACCESS_PASSWORD)}


@router.post("/login")
def login(payload: LoginRequest):
    if not app_settings.ACCESS_PASSWORD:
        return {"token": "", "auth_required": False}
    if not hmac.compare_digest(payload.password, app_settings.ACCESS_PASSWORD):
        raise HTTPException(status_code=401, detail="Code d'accès incorrect.")
    return {"token": compute_access_token(app_settings.ACCESS_PASSWORD), "auth_required": True}
