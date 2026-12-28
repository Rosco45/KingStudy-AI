"""Smart summaries generation, listing, deletion, and PDF/Markdown export."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Setting, Summary
from app.providers.base import AICancellationError, AIProviderError
from app.providers.manager import clear_cancel_token, get_provider_from_settings, register_cancel_token
from app.schemas.schemas import SummaryGenerateRequest
from app.services.ai_generation import generate_summary_markdown
from app.services.export_service import export_summary_pdf

router = APIRouter(prefix="/summaries", tags=["Summaries"])


@router.get("")
def list_summaries(document_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(Summary)
    if document_id is not None:
        q = q.filter(Summary.document_id == document_id)
    return q.order_by(Summary.created_at.desc()).all()


@router.post("/generate")
async def create_summary(payload: SummaryGenerateRequest, db: Session = Depends(get_db)):
    setting = db.query(Setting).first() or Setting()
    provider = get_provider_from_settings(setting)
    cancel_ev = register_cancel_token(payload.task_id) if payload.task_id else None

    try:
        doc, md_content = await generate_summary_markdown(
            db=db,
            provider=provider,
            document_id=payload.document_id,
            summary_type=payload.summary_type,
            cancel_event=cancel_ev,
        )
    except AICancellationError as exc:
        raise HTTPException(status_code=499, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if payload.task_id:
            clear_cancel_token(payload.task_id)

    summary = Summary(
        title=payload.title or f"Résumé ({payload.summary_type}) — {doc.original_filename}",
        summary_type=payload.summary_type,
        content_markdown=md_content,
        subject_id=doc.subject_id,
        document_id=doc.id,
    )
    db.add(summary)
    db.commit()
    db.refresh(summary)
    return summary


@router.delete("/{summary_id}")
def delete_summary(summary_id: int, db: Session = Depends(get_db)):
    s = db.query(Summary).filter(Summary.id == summary_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Résumé introuvable.")
    db.delete(s)
    db.commit()
    return {"deleted": True, "id": summary_id}


@router.get("/{summary_id}/export")
def export_summary(summary_id: int, format: str = "md", db: Session = Depends(get_db)):
    s = db.query(Summary).filter(Summary.id == summary_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Résumé introuvable.")

    if format == "pdf":
        pdf_bytes = export_summary_pdf(s)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="summary_{summary_id}.pdf"'},
        )

    return Response(
        content=f"# {s.title}\n\n{s.content_markdown}",
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="summary_{summary_id}.md"'},
    )
