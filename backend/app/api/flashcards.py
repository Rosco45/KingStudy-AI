"""Flashcards decks, SM-2 review, manual editing, and CSV/JSON/Anki export endpoints."""

import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Flashcard, FlashcardDeck, Setting, StudySession
from app.providers.base import AICancellationError, AIProviderError
from app.providers.manager import clear_cancel_token, get_provider_from_settings, register_cancel_token
from app.schemas.schemas import (
    FlashcardCreate,
    FlashcardDeckOut,
    FlashcardGenerateRequest,
    FlashcardOut,
    FlashcardReviewRequest,
    FlashcardUpdate,
)
from app.services.ai_generation import generate_flashcards
from app.services.export_service import export_deck_csv
from app.services.spaced_repetition import apply_sm2_review

router = APIRouter(prefix="/flashcards", tags=["Flashcards"])


@router.get("", response_model=list[FlashcardDeckOut])
def list_decks(due_only: bool = False, db: Session = Depends(get_db)):
    decks = db.query(FlashcardDeck).order_by(FlashcardDeck.created_at.desc()).all()
    if due_only:
        now = datetime.now(timezone.utc)
        for d in decks:
            d.cards = [c for c in d.cards if c.next_review_at <= now]
    return decks


@router.post("/generate", response_model=FlashcardDeckOut)
async def generate_flashcard_deck(payload: FlashcardGenerateRequest, db: Session = Depends(get_db)):
    setting = db.query(Setting).first() or Setting()
    provider = get_provider_from_settings(setting)
    cancel_ev = register_cancel_token(payload.task_id) if payload.task_id else None

    try:
        doc, ai_res = await generate_flashcards(
            db=db,
            provider=provider,
            document_id=payload.document_id,
            count=payload.count,
            difficulty=payload.difficulty,
            chapter_filter=payload.chapter_filter,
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

    deck = FlashcardDeck(
        title=payload.title or f"Flashcards — {doc.original_filename}",
        description=f"Généré depuis {doc.original_filename} ({payload.difficulty})",
        subject_id=doc.subject_id,
        document_id=doc.id,
    )
    db.add(deck)
    db.commit()
    db.refresh(deck)

    for item in ai_res.flashcards:
        db.add(
            Flashcard(
                deck_id=deck.id,
                front=item.front,
                back=item.back,
                source_page=item.source_page,
                difficulty=payload.difficulty,
            )
        )
    db.commit()
    db.refresh(deck)
    return deck


@router.post("/cards", response_model=FlashcardOut)
def create_card(payload: FlashcardCreate, db: Session = Depends(get_db)):
    deck = db.query(FlashcardDeck).filter(FlashcardDeck.id == payload.deck_id).first()
    if not deck:
        raise HTTPException(status_code=404, detail="Paquet de flashcards introuvable.")
    card = Flashcard(
        deck_id=payload.deck_id,
        front=payload.front,
        back=payload.back,
        source_page=payload.source_page,
        difficulty=payload.difficulty,
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


@router.put("/cards/{card_id}", response_model=FlashcardOut)
def update_card(card_id: int, payload: FlashcardUpdate, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Carte introuvable.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(card, field, val)
    db.commit()
    db.refresh(card)
    return card


@router.delete("/cards/{card_id}")
def delete_card(card_id: int, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Carte introuvable.")
    db.delete(card)
    db.commit()
    return {"deleted": True, "id": card_id}


@router.post("/cards/{card_id}/review", response_model=FlashcardOut)
def review_card(card_id: int, payload: FlashcardReviewRequest, db: Session = Depends(get_db)):
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        raise HTTPException(status_code=404, detail="Carte introuvable.")
    updated = apply_sm2_review(db, card, payload.quality)
    db.add(StudySession(session_type="flashcards", duration_seconds=20))
    db.commit()
    return updated


@router.delete("/decks/{deck_id}")
def delete_deck(deck_id: int, db: Session = Depends(get_db)):
    deck = db.query(FlashcardDeck).filter(FlashcardDeck.id == deck_id).first()
    if not deck:
        raise HTTPException(status_code=404, detail="Paquet introuvable.")
    db.delete(deck)
    db.commit()
    return {"deleted": True, "id": deck_id}


@router.get("/decks/{deck_id}/export")
def export_deck(deck_id: int, format: str = "csv", anki: bool = False, db: Session = Depends(get_db)):
    deck = db.query(FlashcardDeck).filter(FlashcardDeck.id == deck_id).first()
    if not deck:
        raise HTTPException(status_code=404, detail="Paquet introuvable.")

    if format == "json":
        payload = {
            "title": deck.title,
            "cards": [
                {"front": c.front, "back": c.back, "source_page": c.source_page, "difficulty": c.difficulty}
                for c in deck.cards
            ],
        }
        return Response(
            content=json.dumps(payload, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="flashcards_{deck_id}.json"'},
        )

    csv_text = export_deck_csv(deck, anki_compatible=anki)
    suffix = "anki.csv" if anki else "csv"
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="flashcards_{deck_id}.{suffix}"'},
    )
