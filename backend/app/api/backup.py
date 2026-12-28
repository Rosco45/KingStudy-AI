"""Full local backup, restore, and data reset endpoints."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import UPLOADS_DIR
from app.db.database import Base, engine, get_db, init_db
from app.services.export_service import create_backup_zip, restore_backup_zip

router = APIRouter(tags=["Backup & Restore"])


@router.post("/backup")
def backup_data():
    backup_path = create_backup_zip()
    return FileResponse(
        path=backup_path,
        media_type="application/zip",
        filename=backup_path.name,
    )


@router.post("/restore")
async def restore_data(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Veuillez fournir une archive .zip valide.")
    content = await file.read()
    try:
        restore_backup_zip(content)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Échec de restauration : {exc}") from exc
    return {"restored": True, "message": "Sauvegarde restaurée avec succès."}


@router.delete("/data/reset")
def reset_all_local_data(db: Session = Depends(get_db)):
    db.close()
    engine.dispose()
    Base.metadata.drop_all(bind=engine)
    if UPLOADS_DIR.exists():
        for p in UPLOADS_DIR.iterdir():
            if p.is_file() and p.name != ".gitkeep":
                p.unlink(missing_ok=True)
    init_db()
    return {"reset": True, "message": "Toutes les données locales ont été réinitialisées."}
