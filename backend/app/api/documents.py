"""Document upload, preview, search, deletion, and analysis endpoints."""

import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.security import get_unique_upload_path, validate_upload_file
from app.db.database import SessionLocal, get_db
from app.db.models import Document, DocumentPage
from app.schemas.schemas import DocumentOut, DocumentPageOut
from app.services.document_service import analyze_document_sync

router = APIRouter(prefix="/documents", tags=["Documents"])


def _doc_to_out(doc: Document) -> DocumentOut:
    try:
        meta = json.loads(doc.extracted_metadata_json or "{}")
    except Exception:
        meta = {}
    return DocumentOut(
        id=doc.id,
        filename=doc.filename,
        original_filename=doc.original_filename,
        file_type=doc.file_type,
        file_size=doc.file_size,
        page_count=doc.page_count,
        subject_id=doc.subject_id,
        folder_id=doc.folder_id,
        chapter_title=doc.chapter_title,
        analysis_status=doc.analysis_status,
        analysis_progress=doc.analysis_progress,
        analysis_message=doc.analysis_message,
        ocr_used=doc.ocr_used,
        ocr_quality_warning=doc.ocr_quality_warning,
        extracted_metadata=meta,
        created_at=doc.created_at,
        analyzed_at=doc.analyzed_at,
    )


def _run_analysis_bg(document_id: int, force: bool = False) -> None:
    with SessionLocal() as db:
        analyze_document_sync(db, document_id, force=force)


@router.get("", response_model=list[DocumentOut])
def list_documents(
    search: Optional[str] = None,
    subject_id: Optional[int] = None,
    folder_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Document)
    if search:
        q = q.filter(Document.original_filename.ilike(f"%{search}%"))
    if subject_id is not None:
        q = q.filter(Document.subject_id == subject_id)
    if folder_id is not None:
        q = q.filter(Document.folder_id == folder_id)
    docs = q.order_by(Document.created_at.desc()).all()
    return [_doc_to_out(d) for d in docs]


@router.post("/upload", response_model=list[DocumentOut])
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    subject_id: Optional[int] = Form(default=None),
    folder_id: Optional[int] = Form(default=None),
    chapter_title: str = Form(default=""),
    auto_analyze: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="Aucun fichier fourni.")

    created_docs: list[Document] = []
    for file in files:
        content = await file.read()
        ext = validate_upload_file(file, content)
        dest_path = get_unique_upload_path(file.filename or "cours.pdf")
        dest_path.write_bytes(content)

        doc = Document(
            filename=dest_path.name,
            original_filename=Path(file.filename or dest_path.name).name,
            file_path=str(dest_path),
            file_type=ext.lstrip("."),
            file_size=len(content),
            subject_id=subject_id,
            folder_id=folder_id,
            chapter_title=chapter_title,
            analysis_status="pending",
            analysis_progress=0,
            analysis_message="En attente d'analyse...",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        created_docs.append(doc)

        if auto_analyze:
            background_tasks.add_task(_run_analysis_bg, doc.id, False)

    return [_doc_to_out(d) for d in created_docs]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    return _doc_to_out(doc)


@router.get("/{document_id}/pages", response_model=list[DocumentPageOut])
def get_document_pages(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    pages = (
        db.query(DocumentPage)
        .filter(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
        .all()
    )
    return [
        DocumentPageOut(
            id=p.id,
            page_number=p.page_number,
            text_content=p.text_content,
            headings=json.loads(p.headings_json or "[]"),
            is_ocr=p.is_ocr,
            char_count=p.char_count,
            ocr_confidence=p.ocr_confidence,
        )
        for p in pages
    ]


@router.get("/{document_id}/file")
def download_or_preview_file(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    path = Path(doc.file_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Fichier physique introuvable.")
    media_type = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "txt": "text/plain; charset=utf-8",
    }.get(doc.file_type, "application/octet-stream")
    return FileResponse(path, media_type=media_type, filename=doc.original_filename)


@router.post("/{document_id}/analyze", response_model=DocumentOut)
def analyze_document(
    document_id: int,
    force: bool = False,
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    updated = analyze_document_sync(db, document_id, force=force)
    return _doc_to_out(updated)


@router.get("/{document_id}/status")
def get_document_status(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    return {
        "id": doc.id,
        "analysis_status": doc.analysis_status,
        "analysis_progress": doc.analysis_progress,
        "analysis_message": doc.analysis_message,
        "page_count": doc.page_count,
        "ocr_used": doc.ocr_used,
        "ocr_quality_warning": doc.ocr_quality_warning,
    }


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    path = Path(doc.file_path)
    if path.is_file():
        path.unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
    return {"deleted": True, "id": document_id}
