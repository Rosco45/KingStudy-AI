"""KingStudy AI FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import is_valid_token
from app.api.router import api_router
from app.core.config import app_settings
from app.db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=app_settings.APP_NAME,
    version=app_settings.APP_VERSION,
    description="API REST locale/cloud pour l'analyse de cours (PDF/DOCX/TXT) et la révision interactive.",
    lifespan=lifespan,
)

_origins = list(app_settings.CORS_ORIGINS)
if app_settings.EXTRA_CORS_ORIGINS:
    _origins.extend([o.strip() for o in app_settings.EXTRA_CORS_ORIGINS.split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def access_password_middleware(request: Request, call_next):
    if app_settings.ACCESS_PASSWORD and request.url.path.startswith("/api/"):
        if request.method == "OPTIONS" or request.url.path in (
            "/api/auth/status",
            "/api/auth/login",
            "/api/health",
        ):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        token = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
        if not token:
            token = request.query_params.get("token", "")
        if not is_valid_token(token):
            return JSONResponse(status_code=401, content={"detail": "Authentification requise."})

    return await call_next(request)

app.include_router(api_router, prefix=app_settings.API_PREFIX)


@app.get("/")
def root():
    return {"name": app_settings.APP_NAME, "version": app_settings.APP_VERSION, "docs": "/docs"}
