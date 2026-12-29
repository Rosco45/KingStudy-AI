"""Application configuration with cross-platform paths and local-first defaults."""

from pathlib import Path
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parents[3]  # KingStudy-AI/
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
BACKUPS_DIR = DATA_DIR / "backups"
VECTORSTORE_DIR = DATA_DIR / "vectorstore"
MODELS_DIR = DATA_DIR / "models"
DB_PATH = DATA_DIR / "kingstudy.db"


class Settings(BaseSettings):
    APP_NAME: str = "KingStudy AI"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"
    DATABASE_URL: str = f"sqlite:///{DB_PATH}"

    # Local CORS origins + optional comma-separated cloud origins (e.g. Vercel URL)
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    EXTRA_CORS_ORIGINS: str = ""

    # Optional access password when deploying online (empty = disabled for local mode)
    ACCESS_PASSWORD: str = ""

    # Optional server-side cloud API keys
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # File upload limits
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: set[str] = {".pdf", ".docx", ".txt"}

    # Default AI configuration
    DEFAULT_AI_PROVIDER: str = "llamacpp"
    DEFAULT_AI_MODEL: str = ""
    DEFAULT_OLLAMA_URL: str = "http://127.0.0.1:11434"
    DEFAULT_OLLAMA_MODEL: str = "qwen3:4b"
    DEFAULT_EMBEDDING_MODEL: str = "nomic-embed-text"
    DEFAULT_LMSTUDIO_URL: str = "http://127.0.0.1:1234/v1"

    model_config = {"env_prefix": "KINGSTUDY_", "extra": "ignore"}


app_settings = Settings()

# Ensure required local directories exist
for _dir in (DATA_DIR, UPLOADS_DIR, BACKUPS_DIR, VECTORSTORE_DIR, MODELS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
