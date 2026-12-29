"""SQLite database engine, session factory, and initialization."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import app_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


def _make_engine(database_url: str):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    eng = create_engine(database_url, connect_args=connect_args, echo=False, future=True)

    if database_url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return eng


engine = _make_engine(app_settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency providing a transactional database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables, apply lightweight column migrations, and ensure default settings exist."""
    from sqlalchemy import text
    from app.db import models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Lightweight migration for existing SQLite databases
    with engine.connect() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(settings)")).fetchall()]
        if cols and "gemini_api_key" not in cols:
            conn.execute(text("ALTER TABLE settings ADD COLUMN gemini_api_key VARCHAR(255) DEFAULT ''"))
            conn.commit()
        if cols and "groq_api_key" not in cols:
            conn.execute(text("ALTER TABLE settings ADD COLUMN groq_api_key VARCHAR(255) DEFAULT ''"))
            conn.commit()

    with SessionLocal() as db:
        existing = db.query(models.Setting).first()
        if not existing:
            default_model = app_settings.DEFAULT_AI_MODEL
            if not default_model:
                if app_settings.DEFAULT_AI_PROVIDER == "groq":
                    default_model = "openai/gpt-oss-20b"
                elif app_settings.DEFAULT_AI_PROVIDER == "gemini":
                    default_model = "gemini-2.5-flash"
                else:
                    default_model = app_settings.DEFAULT_OLLAMA_MODEL

            default_setting = models.Setting(
                id=1,
                theme="light",
                language="fr",
                ai_provider=app_settings.DEFAULT_AI_PROVIDER,
                ai_model=default_model,
                ollama_url=app_settings.DEFAULT_OLLAMA_URL,
                lmstudio_url=app_settings.DEFAULT_LMSTUDIO_URL,
                llamacpp_model_path="",
                llamacpp_threads=4,
                llamacpp_ctx_size=4096,
                llamacpp_gpu_layers=0,
                embedding_model=app_settings.DEFAULT_EMBEDDING_MODEL,
                default_difficulty="moyen",
                default_question_count=10,
                ocr_enabled=True,
                ocr_languages="fra+eng",
                remote_api_enabled=False,
            )
            db.add(default_setting)
            db.commit()
