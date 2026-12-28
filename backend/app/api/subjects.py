"""Subjects and folders management endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Document, Folder, Subject
from app.schemas.schemas import FolderCreate, FolderOut, SubjectCreate, SubjectOut, SubjectUpdate

router = APIRouter(prefix="/subjects", tags=["Subjects & Folders"])


@router.get("", response_model=list[SubjectOut])
def list_subjects(db: Session = Depends(get_db)):
    subjects = db.query(Subject).order_by(Subject.name).all()
    results: list[SubjectOut] = []
    for s in subjects:
        doc_count = db.query(Document).filter(Document.subject_id == s.id).count()
        results.append(
            SubjectOut(
                id=s.id,
                name=s.name,
                description=s.description,
                color=s.color,
                icon=s.icon,
                created_at=s.created_at,
                document_count=doc_count,
            )
        )
    return results


@router.post("", response_model=SubjectOut)
def create_subject(payload: SubjectCreate, db: Session = Depends(get_db)):
    existing = db.query(Subject).filter(Subject.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(status_code=409, detail="Une matière avec ce nom existe déjà.")
    subj = Subject(
        name=payload.name.strip(),
        description=payload.description,
        color=payload.color,
        icon=payload.icon,
    )
    db.add(subj)
    db.commit()
    db.refresh(subj)
    return SubjectOut(
        id=subj.id,
        name=subj.name,
        description=subj.description,
        color=subj.color,
        icon=subj.icon,
        created_at=subj.created_at,
        document_count=0,
    )


@router.put("/{subject_id}", response_model=SubjectOut)
def update_subject(subject_id: int, payload: SubjectUpdate, db: Session = Depends(get_db)):
    subj = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Matière introuvable.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(subj, field, value)
    db.commit()
    db.refresh(subj)
    doc_count = db.query(Document).filter(Document.subject_id == subj.id).count()
    return SubjectOut(
        id=subj.id,
        name=subj.name,
        description=subj.description,
        color=subj.color,
        icon=subj.icon,
        created_at=subj.created_at,
        document_count=doc_count,
    )


@router.delete("/{subject_id}")
def delete_subject(subject_id: int, db: Session = Depends(get_db)):
    subj = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Matière introuvable.")
    db.delete(subj)
    db.commit()
    return {"deleted": True, "id": subject_id}


@router.get("/{subject_id}/folders", response_model=list[FolderOut])
def list_folders(subject_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Folder)
        .filter(Folder.subject_id == subject_id)
        .order_by(Folder.chapter_number, Folder.name)
        .all()
    )


@router.post("/folders", response_model=FolderOut)
def create_folder(payload: FolderCreate, db: Session = Depends(get_db)):
    subj = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subj:
        raise HTTPException(status_code=404, detail="Matière parente introuvable.")
    folder = Folder(
        subject_id=payload.subject_id,
        parent_id=payload.parent_id,
        name=payload.name.strip(),
        chapter_number=payload.chapter_number,
    )
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return folder


@router.delete("/folders/{folder_id}")
def delete_folder(folder_id: int, db: Session = Depends(get_db)):
    folder = db.query(Folder).filter(Folder.id == folder_id).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Dossier introuvable.")
    db.delete(folder)
    db.commit()
    return {"deleted": True, "id": folder_id}
