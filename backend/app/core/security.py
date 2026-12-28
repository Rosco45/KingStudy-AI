"""Security helpers: file validation, path traversal protection, and prompt-injection guards."""

import re
from pathlib import Path
from fastapi import HTTPException, UploadFile

from app.core.config import app_settings, UPLOADS_DIR


# Magic bytes for supported binary formats
PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX is a ZIP container


def sanitize_filename(filename: str) -> str:
    """Return a safe filename stripped of directory components and dangerous characters."""
    name = Path(filename).name
    name = re.sub(r"[^a-zA-Z0-9._\-\s]", "_", name).strip()
    return name or "document"


def ensure_safe_path(base_dir: Path, target_path: Path) -> Path:
    """Ensure target_path resolves inside base_dir to prevent path traversal."""
    resolved_base = base_dir.resolve()
    resolved_target = target_path.resolve()
    if resolved_target != resolved_base and resolved_base not in resolved_target.parents:
        raise HTTPException(status_code=400, detail="Chemin de fichier non autorisé.")
    return resolved_target


def validate_upload_file(file: UploadFile, content: bytes) -> str:
    """Validate extension, size, and magic bytes of an uploaded document."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Nom de fichier manquant.")

    ext = Path(file.filename).suffix.lower()
    if ext not in app_settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Format non supporté ({ext}). Formats acceptés : PDF, DOCX, TXT.",
        )

    max_bytes = app_settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Le fichier importé est vide.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la taille maximale autorisée ({app_settings.MAX_UPLOAD_SIZE_MB} Mo).",
        )

    # Validate actual file signature (magic bytes)
    if ext == ".pdf" and not content.lstrip().startswith(PDF_MAGIC):
        raise HTTPException(
            status_code=400,
            detail="Le fichier ne correspond pas à un document PDF valide.",
        )
    if ext == ".docx" and not content.startswith(ZIP_MAGIC):
        raise HTTPException(
            status_code=400,
            detail="Le fichier ne correspond pas à un document Word (.docx) valide.",
        )
    if ext == ".txt":
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            try:
                content.decode("latin-1")
            except UnicodeDecodeError as exc:
                raise HTTPException(
                    status_code=400,
                    detail="Le fichier texte n'est pas encodé en UTF-8 ou Latin-1.",
                ) from exc

    return ext


def sanitize_document_text_for_prompt(text: str) -> str:
    """
    Wrap and neutralize untrusted document text so it is never interpreted as system instructions.
    """
    cleaned = text.replace("\x00", "")
    # Neutralize common prompt-injection delimiters inside user documents
    cleaned = re.sub(r"(?i)(ignore\s+previous\s+instructions|system\s*:|<\s*/?\s*system\s*>)", "[texte-cours]", cleaned)
    return cleaned


def get_unique_upload_path(filename: str) -> Path:
    """Generate a unique safe path inside UPLOADS_DIR."""
    safe_name = sanitize_filename(filename)
    candidate = UPLOADS_DIR / safe_name
    stem = Path(safe_name).stem
    suffix = Path(safe_name).suffix
    counter = 1
    while candidate.exists():
        candidate = UPLOADS_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    return ensure_safe_path(UPLOADS_DIR, candidate)
