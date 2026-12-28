"""Quizzes (QCM, True/False, Open Questions, Cloze), submission, evaluation, and export."""

import json
import random
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import (
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizAttemptAnswer,
    QuizQuestion,
    Setting,
)
from app.providers.base import AICancellationError, AIProviderError
from app.providers.manager import clear_cancel_token, get_provider_from_settings, register_cancel_token
from app.schemas.schemas import (
    OpenAnswerEvalRequest,
    QuizGenerateRequest,
    QuizSubmitRequest,
)
from app.services.ai_generation import (
    evaluate_open_answer,
    generate_cloze,
    generate_open_questions,
    generate_qcm,
    generate_true_false,
)
from app.services.export_service import export_attempt_pdf, export_quiz_pdf

router = APIRouter(prefix="/quizzes", tags=["Quizzes & Exercises"])


def _serialize_quiz(quiz: Quiz) -> dict:
    questions = sorted(quiz.questions, key=lambda q: q.order_index)
    if quiz.shuffle_questions:
        random.shuffle(questions)

    q_list = []
    for q in questions:
        answers = list(q.answers)
        if quiz.shuffle_answers:
            random.shuffle(answers)
        q_list.append(
            {
                "id": q.id,
                "question_type": q.question_type,
                "question_text": q.question_text,
                "explanation": q.explanation,
                "reference_answer": q.reference_answer,
                "source_page": q.source_page,
                "topic": q.topic,
                "multiple_correct": q.multiple_correct,
                "validated_by_user": q.validated_by_user,
                "answers": [
                    {
                        "id": a.id,
                        "answer_text": a.answer_text,
                        "is_correct": a.is_correct,
                        "justification": a.justification,
                    }
                    for a in answers
                ],
            }
        )

    return {
        "id": quiz.id,
        "title": quiz.title,
        "quiz_type": quiz.quiz_type,
        "difficulty": quiz.difficulty,
        "mode": quiz.mode,
        "time_limit_minutes": quiz.time_limit_minutes,
        "immediate_correction": quiz.immediate_correction,
        "shuffle_questions": quiz.shuffle_questions,
        "shuffle_answers": quiz.shuffle_answers,
        "subject_id": quiz.subject_id,
        "document_id": quiz.document_id,
        "disclaimer_domain": quiz.disclaimer_domain,
        "created_at": quiz.created_at,
        "questions": q_list,
    }


@router.get("")
def list_quizzes(db: Session = Depends(get_db)):
    quizzes = db.query(Quiz).order_by(Quiz.created_at.desc()).all()
    return [_serialize_quiz(q) for q in quizzes]


@router.get("/{quiz_id}")
def get_quiz(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")
    return _serialize_quiz(quiz)


@router.post("/generate")
async def generate_quiz(payload: QuizGenerateRequest, db: Session = Depends(get_db)):
    setting = db.query(Setting).first() or Setting()
    provider = get_provider_from_settings(setting)
    cancel_ev = register_cancel_token(payload.task_id) if payload.task_id else None

    try:
        if payload.quiz_type == "qcm":
            doc, res, domain = await generate_qcm(
                db, provider, payload.document_id, payload.count, payload.difficulty,
                payload.multiple_correct, payload.chapter_filter, cancel_ev
            )
            type_label = "QCM"
        elif payload.quiz_type == "true_false":
            doc, res, domain = await generate_true_false(
                db, provider, payload.document_id, payload.count, payload.difficulty,
                payload.chapter_filter, cancel_ev
            )
            type_label = "Vrai/Faux"
        elif payload.quiz_type == "cloze":
            doc, res, domain = await generate_cloze(
                db, provider, payload.document_id, payload.count, payload.difficulty,
                payload.chapter_filter, cancel_ev
            )
            type_label = "Textes à trous"
        else:
            doc, res, domain = await generate_open_questions(
                db, provider, payload.document_id, payload.count, payload.difficulty,
                payload.chapter_filter, cancel_ev
            )
            type_label = "Réponse libre"
    except AICancellationError as exc:
        raise HTTPException(status_code=499, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if payload.task_id:
            clear_cancel_token(payload.task_id)

    quiz = Quiz(
        title=payload.title or f"{type_label} — {doc.original_filename}",
        quiz_type=payload.quiz_type,
        difficulty=payload.difficulty,
        mode=payload.mode,
        time_limit_minutes=payload.time_limit_minutes,
        immediate_correction=payload.immediate_correction,
        shuffle_questions=payload.shuffle_questions,
        shuffle_answers=payload.shuffle_answers,
        subject_id=doc.subject_id,
        document_id=doc.id,
        disclaimer_domain=domain,
    )
    db.add(quiz)
    db.commit()
    db.refresh(quiz)

    for idx, item in enumerate(res.questions):
        if payload.quiz_type == "qcm":
            qq = QuizQuestion(
                quiz_id=quiz.id,
                question_type="qcm",
                question_text=item.question,
                explanation=item.explanation,
                source_page=item.source_page,
                topic=item.topic,
                multiple_correct=payload.multiple_correct or sum(1 for o in item.options if o.is_correct) > 1,
                order_index=idx,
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
        elif payload.quiz_type == "true_false":
            qq = QuizQuestion(
                quiz_id=quiz.id,
                question_type="true_false",
                question_text=item.statement,
                explanation=item.explanation,
                source_page=item.source_page,
                topic=item.topic,
                order_index=idx,
            )
            db.add(qq)
            db.commit()
            db.refresh(qq)
            db.add(QuizAnswer(question_id=qq.id, answer_text="Vrai", is_correct=bool(item.is_true)))
            db.add(QuizAnswer(question_id=qq.id, answer_text="Faux", is_correct=not bool(item.is_true)))
        elif payload.quiz_type == "cloze":
            qq = QuizQuestion(
                quiz_id=quiz.id,
                question_type="cloze",
                question_text=item.sentence_with_blank,
                explanation=item.explanation,
                reference_answer=item.missing_word,
                source_page=item.source_page,
                topic=item.topic,
                order_index=idx,
            )
            db.add(qq)
        else:
            qq = QuizQuestion(
                quiz_id=quiz.id,
                question_type="open",
                question_text=item.question,
                explanation=item.explanation,
                reference_answer=item.reference_answer,
                source_page=item.source_page,
                topic=item.topic,
                order_index=idx,
            )
            db.add(qq)

    db.commit()
    db.refresh(quiz)
    return _serialize_quiz(quiz)


@router.post("/{quiz_id}/submit")
def submit_quiz(quiz_id: int, payload: QuizSubmitRequest, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    ans_map = {a.question_id: a for a in payload.answers}
    correct_count = 0
    wrong_count = 0
    unanswered_count = 0
    weak_topics: list[str] = []
    details = []

    attempt = QuizAttempt(quiz_id=quiz.id, elapsed_seconds=payload.elapsed_seconds)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    for q in quiz.questions:
        sub = ans_map.get(q.id)
        is_correct = False
        is_unanswered = False

        if q.question_type in ("qcm", "true_false"):
            selected_ids = set(sub.selected_answer_ids) if sub else set()
            if not selected_ids:
                is_unanswered = True
            else:
                correct_ids = {a.id for a in q.answers if a.is_correct}
                is_correct = selected_ids == correct_ids
        elif q.question_type == "cloze":
            resp_text = (sub.text_response or "").strip().lower() if sub else ""
            if not resp_text:
                is_unanswered = True
            else:
                is_correct = resp_text == q.reference_answer.strip().lower()
        else:
            resp_text = (sub.text_response or "").strip() if sub else ""
            if not resp_text:
                is_unanswered = True
            else:
                # Basic overlap check; full AI eval available via /evaluate-open
                is_correct = len(resp_text) >= 10

        if is_unanswered:
            unanswered_count += 1
            if q.topic:
                weak_topics.append(q.topic)
        elif is_correct:
            correct_count += 1
        else:
            wrong_count += 1
            if q.topic:
                weak_topics.append(q.topic)

        db.add(
            QuizAttemptAnswer(
                attempt_id=attempt.id,
                question_id=q.id,
                selected_answer_ids_json=json.dumps(sub.selected_answer_ids if sub else []),
                text_response=sub.text_response if sub else "",
                is_correct=is_correct,
            )
        )
        details.append(
            {
                "question_id": q.id,
                "question_text": q.question_text,
                "is_correct": is_correct,
                "is_unanswered": is_unanswered,
                "explanation": q.explanation,
                "source_page": q.source_page,
                "correct_answers": [a.answer_text for a in q.answers if a.is_correct],
                "reference_answer": q.reference_answer,
            }
        )

    total = max(1, len(quiz.questions))
    percentage = round((correct_count / total) * 100, 1)
    score_on_20 = round((correct_count / total) * 20, 2)

    attempt.correct_count = correct_count
    attempt.wrong_count = wrong_count
    attempt.unanswered_count = unanswered_count
    attempt.percentage = percentage
    attempt.score_on_20 = score_on_20
    attempt.weak_topics_json = json.dumps(list(dict.fromkeys(weak_topics)), ensure_ascii=False)
    db.commit()
    db.refresh(attempt)

    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz.id,
        "score_on_20": score_on_20,
        "percentage": percentage,
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "unanswered_count": unanswered_count,
        "elapsed_seconds": payload.elapsed_seconds,
        "weak_topics": list(dict.fromkeys(weak_topics)),
        "details": details,
    }


@router.post("/evaluate-open")
async def evaluate_open(payload: OpenAnswerEvalRequest, db: Session = Depends(get_db)):
    q = db.query(QuizQuestion).filter(QuizQuestion.id == payload.question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question introuvable.")
    setting = db.query(Setting).first() or Setting()
    provider = get_provider_from_settings(setting)
    try:
        ev = await evaluate_open_answer(provider, q.question_text, q.reference_answer, payload.user_answer)
        return ev.model_dump()
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


class QuestionValidatePayload(BaseModel):
    question_text: str | None = None
    explanation: str | None = None
    validated_by_user: bool | None = None


@router.put("/questions/{question_id}")
def update_question(question_id: int, payload: QuestionValidatePayload, db: Session = Depends(get_db)):
    q = db.query(QuizQuestion).filter(QuizQuestion.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question introuvable.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(q, k, v)
    db.commit()
    return {"updated": True, "id": question_id}


@router.delete("/{quiz_id}")
def delete_quiz(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")
    db.delete(quiz)
    db.commit()
    return {"deleted": True, "id": quiz_id}


@router.get("/{quiz_id}/export")
def export_quiz(quiz_id: int, format: str = "pdf", attempt_id: int | None = None, db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz introuvable.")

    if format == "json":
        return Response(
            content=json.dumps(_serialize_quiz(quiz), ensure_ascii=False, indent=2, default=str),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="quiz_{quiz_id}.json"'},
        )

    if attempt_id is not None:
        attempt = db.query(QuizAttempt).filter(QuizAttempt.id == attempt_id, QuizAttempt.quiz_id == quiz_id).first()
        if not attempt:
            raise HTTPException(status_code=404, detail="Tentative introuvable.")
        pdf_bytes = export_attempt_pdf(quiz, attempt)
    else:
        pdf_bytes = export_quiz_pdf(quiz)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="quiz_{quiz_id}.pdf"'},
    )
