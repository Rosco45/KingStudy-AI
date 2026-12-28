"""Mock exams creation combining multiple documents and question types."""

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Exam, Quiz, QuizAnswer, QuizQuestion, Setting
from app.providers.base import AICancellationError, AIProviderError
from app.providers.manager import clear_cancel_token, get_provider_from_settings, register_cancel_token
from app.schemas.schemas import ExamCreateRequest
from app.services.ai_generation import (
    generate_cloze,
    generate_open_questions,
    generate_qcm,
    generate_true_false,
)

router = APIRouter(prefix="/exams", tags=["Mock Exams"])


@router.get("")
def list_exams(db: Session = Depends(get_db)):
    exams = db.query(Exam).order_by(Exam.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "title": e.title,
            "subject_ids": json.loads(e.subject_ids_json or "[]"),
            "document_ids": json.loads(e.document_ids_json or "[]"),
            "question_types": json.loads(e.question_types_json or "[]"),
            "difficulty": e.difficulty,
            "total_points": e.total_points,
            "duration_minutes": e.duration_minutes,
            "quiz_id": e.quiz_id,
            "created_at": e.created_at,
        }
        for e in exams
    ]


@router.post("/create")
async def create_exam(payload: ExamCreateRequest, db: Session = Depends(get_db)):
    setting = db.query(Setting).first() or Setting()
    provider = get_provider_from_settings(setting)
    cancel_ev = register_cancel_token(payload.task_id) if payload.task_id else None

    quiz = Quiz(
        title=payload.title,
        quiz_type="mixed" if len(payload.question_types) > 1 else payload.question_types[0],
        difficulty=payload.difficulty,
        mode="exam",
        time_limit_minutes=payload.duration_minutes,
        immediate_correction=False,
        shuffle_questions=True,
        shuffle_answers=True,
        subject_id=payload.subject_ids[0] if payload.subject_ids else None,
        document_id=payload.document_ids[0],
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)

    order_idx = 0
    per_combo = max(1, payload.question_count // (len(payload.document_ids) * len(payload.question_types)))

    try:
        for doc_id in payload.document_ids:
            for qtype in payload.question_types:
                if order_idx >= payload.question_count:
                    break
                count_now = min(per_combo, payload.question_count - order_idx)
                if qtype == "qcm":
                    _, res, domain = await generate_qcm(
                        db, provider, doc_id, count_now, payload.difficulty, False, None, cancel_ev
                    )
                    if domain and not quiz.disclaimer_domain:
                        quiz.disclaimer_domain = domain
                    for item in res.questions:
                        qq = QuizQuestion(
                            quiz_id=quiz.id,
                            question_type="qcm",
                            question_text=item.question,
                            explanation=item.explanation,
                            source_page=item.source_page,
                            topic=item.topic,
                            order_index=order_idx,
                        )
                        db.add(qq)
                        db.commit()
                        db.refresh(qq)
                        for opt in item.options:
                            db.add(
                                QuizAnswer(
                                    question_id=qq.id,
                                    answer_text=opt.text,
                                    is_correct=opt.is_correct,
                                    justification=opt.justification,
                                )
                            )
                        order_idx += 1
                elif qtype == "true_false":
                    _, res, _ = await generate_true_false(
                        db, provider, doc_id, count_now, payload.difficulty, None, cancel_ev
                    )
                    for item in res.questions:
                        qq = QuizQuestion(
                            quiz_id=quiz.id,
                            question_type="true_false",
                            question_text=item.statement,
                            explanation=item.explanation,
                            source_page=item.source_page,
                            topic=item.topic,
                            order_index=order_idx,
                        )
                        db.add(qq)
                        db.commit()
                        db.refresh(qq)
                        db.add(QuizAnswer(question_id=qq.id, answer_text="Vrai", is_correct=item.is_true))
                        db.add(QuizAnswer(question_id=qq.id, answer_text="Faux", is_correct=not item.is_true))
                        order_idx += 1
                elif qtype == "cloze":
                    _, res, _ = await generate_cloze(
                        db, provider, doc_id, count_now, payload.difficulty, None, cancel_ev
                    )
                    for item in res.questions:
                        db.add(
                            QuizQuestion(
                                quiz_id=quiz.id,
                                question_type="cloze",
                                question_text=item.sentence_with_blank,
                                explanation=item.explanation,
                                reference_answer=item.missing_word,
                                source_page=item.source_page,
                                topic=item.topic,
                                order_index=order_idx,
                            )
                        )
                        order_idx += 1
                else:
                    _, res, _ = await generate_open_questions(
                        db, provider, doc_id, count_now, payload.difficulty, None, cancel_ev
                    )
                    for item in res.questions:
                        db.add(
                            QuizQuestion(
                                quiz_id=quiz.id,
                                question_type="open",
                                question_text=item.question,
                                explanation=item.explanation,
                                reference_answer=item.reference_answer,
                                source_page=item.source_page,
                                topic=item.topic,
                                order_index=order_idx,
                            )
                        )
                        order_idx += 1
        db.commit()
    except AICancellationError as exc:
        db.delete(quiz)
        db.commit()
        raise HTTPException(status_code=499, detail=str(exc)) from exc
    except (AIProviderError, ValueError) as exc:
        db.delete(quiz)
        db.commit()
        raise HTTPException(status_code=503 if isinstance(exc, AIProviderError) else 400, detail=str(exc)) from exc
    finally:
        if payload.task_id:
            clear_cancel_token(payload.task_id)

    exam = Exam(
        title=payload.title,
        subject_ids_json=json.dumps(payload.subject_ids),
        document_ids_json=json.dumps(payload.document_ids),
        question_types_json=json.dumps(payload.question_types),
        difficulty=payload.difficulty,
        total_points=payload.total_points,
        duration_minutes=payload.duration_minutes,
        quiz_id=quiz.id,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return {"id": exam.id, "title": exam.title, "quiz_id": quiz.id, "question_count": order_idx}


@router.delete("/{exam_id}")
def delete_exam(exam_id: int, db: Session = Depends(get_db)):
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examen introuvable.")
    db.delete(exam)
    db.commit()
    return {"deleted": True, "id": exam_id}
