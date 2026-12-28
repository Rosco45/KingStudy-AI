"""RAG Pedagogical Chat Assistant endpoints with page citations."""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import sanitize_document_text_for_prompt
from app.db.database import get_db
from app.db.models import Conversation, Message, Setting, StudySession
from app.providers.base import AICancellationError, AIProviderError
from app.providers.manager import clear_cancel_token, get_provider_from_settings, register_cancel_token
from app.schemas.schemas import ChatRequest
from app.services.rag_service import ensure_document_embeddings, retrieve_relevant_chunks

router = APIRouter(prefix="/chat", tags=["AI Pedagogical Assistant"])


@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db)):
    convs = db.query(Conversation).order_by(Conversation.updated_at.desc()).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "document_ids": json.loads(c.document_ids_json or "[]"),
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in convs
    ]


@router.get("/conversations/{conv_id}/messages")
def get_messages(conv_id: int, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conv_id)
        .order_by(Message.created_at)
        .all()
    )
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "citations": json.loads(m.citations_json or "[]"),
            "created_at": m.created_at,
        }
        for m in msgs
    ]


@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: int, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    db.delete(conv)
    db.commit()
    return {"deleted": True, "id": conv_id}


@router.post("")
async def send_chat_message(payload: ChatRequest, db: Session = Depends(get_db)):
    if not payload.document_ids and not payload.conversation_id:
        raise HTTPException(
            status_code=400,
            detail="Veuillez sélectionner au moins un cours analysé pour interroger l'assistant.",
        )

    if payload.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation introuvable.")
        doc_ids = payload.document_ids or json.loads(conv.document_ids_json or "[]")
    else:
        conv = Conversation(
            title=payload.message[:60] + ("..." if len(payload.message) > 60 else ""),
            document_ids_json=json.dumps(payload.document_ids),
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        doc_ids = payload.document_ids

    setting = db.query(Setting).first() or Setting()
    provider = get_provider_from_settings(setting)
    cancel_ev = register_cancel_token(payload.task_id) if payload.task_id else None

    # Compute missing embeddings lazily if provider supports it
    for did in doc_ids:
        await ensure_document_embeddings(db, did, provider)

    chunks = await retrieve_relevant_chunks(db, doc_ids, payload.message, provider=provider, top_k=5)
    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="Aucun passage analysé trouvé dans les cours sélectionnés. Analysez d'abord le document.",
        )

    context_str = "\n\n---\n\n".join(
        f"[Source: {c['filename']} | Page {c['page_number']}]\n{sanitize_document_text_for_prompt(c['content'])}"
        for c in chunks
    )

    system_prompt = (
        "Tu es l'assistant pédagogique KingStudy AI. Réponds en français (ou dans la langue de la question) "
        "en t'appuyant UNIQUEMENT sur les passages de cours fournis ci-dessous. "
        "Cite toujours les pages sources (ex: [Page 4]). "
        "Si l'information demandée ne figure PAS dans les extraits fournis, indique-le clairement sans inventer."
    )
    user_prompt = f"""PASSAGES PERTINENTS DU COURS :
{context_str}

QUESTION DE L'ÉTUDIANT :
{payload.message}"""

    try:
        reply = await provider.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            json_mode=False,
            temperature=0.25,
            max_tokens=1800,
            cancel_event=cancel_ev,
        )
    except AICancellationError as exc:
        raise HTTPException(status_code=499, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        if payload.task_id:
            clear_cancel_token(payload.task_id)

    citations = [
        {
            "document_id": c["document_id"],
            "filename": c["filename"],
            "page_number": c["page_number"],
            "excerpt": c["content"][:180] + "...",
        }
        for c in chunks
    ]

    user_msg = Message(conversation_id=conv.id, role="user", content=payload.message, citations_json="[]")
    ai_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=reply,
        citations_json=json.dumps(citations, ensure_ascii=False),
    )
    db.add(user_msg)
    db.add(ai_msg)
    db.add(StudySession(session_type="chat", duration_seconds=60))
    db.commit()

    return {
        "conversation_id": conv.id,
        "reply": reply,
        "citations": citations,
    }
