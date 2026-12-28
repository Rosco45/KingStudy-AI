"""Real-time study statistics computed directly from SQLite (zero fake data)."""

import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy.orm import Session

from app.db.models import (
    Document,
    Flashcard,
    Quiz,
    QuizAttempt,
    StudySession,
    Subject,
)


def compute_dashboard_statistics(db: Session) -> dict[str, Any]:
    now = datetime.now(timezone.utc)

    doc_count = db.query(Document).count()
    subject_count = db.query(Subject).count()
    flashcard_count = db.query(Flashcard).count()
    mastered_flashcards = db.query(Flashcard).filter(Flashcard.mastered.is_(True)).count()
    due_flashcards = db.query(Flashcard).filter(Flashcard.next_review_at <= now).count()

    attempts = db.query(QuizAttempt).order_by(QuizAttempt.completed_at.desc()).all()
    quiz_attempts_count = len(attempts)
    avg_success_rate = (
        round(sum(a.percentage for a in attempts) / quiz_attempts_count, 1)
        if quiz_attempts_count > 0
        else 0.0
    )

    sessions = db.query(StudySession).all()
    total_study_seconds = sum(s.duration_seconds for s in sessions) + sum(
        a.elapsed_seconds for a in attempts
    )

    # Weak topics from quiz attempts
    weak_topic_counts: dict[str, int] = defaultdict(int)
    for a in attempts:
        try:
            for topic in json.loads(a.weak_topics_json or "[]"):
                weak_topic_counts[topic] += 1
        except Exception:
            pass
    weak_topics = [
        {"topic": t, "count": c}
        for t, c in sorted(weak_topic_counts.items(), key=lambda x: x[1], reverse=True)[:8]
    ]

    # Subject mastery from real quiz attempts linked to subjects
    subjects = db.query(Subject).all()
    subject_stats = []
    for subj in subjects:
        subj_quizzes = db.query(Quiz.id).filter(Quiz.subject_id == subj.id).all()
        q_ids = [q[0] for q in subj_quizzes]
        subj_attempts = [a for a in attempts if a.quiz_id in q_ids]
        if subj_attempts:
            avg_pct = round(sum(a.percentage for a in subj_attempts) / len(subj_attempts), 1)
            subject_stats.append(
                {
                    "subject_id": subj.id,
                    "name": subj.name,
                    "color": subj.color,
                    "average_percentage": avg_pct,
                    "attempts": len(subj_attempts),
                }
            )

    best_subjects = sorted(subject_stats, key=lambda x: x["average_percentage"], reverse=True)[:5]
    weakest_subjects = sorted(subject_stats, key=lambda x: x["average_percentage"])[:5]

    # Progression series (daily: last 7 days, weekly: last 4 weeks, monthly: last 6 months)
    daily_map: dict[str, dict[str, Any]] = {}
    for i in range(6, -1, -1):
        d = (now - timedelta(days=i)).strftime("%Y-%m-%d")
        daily_map[d] = {"label": d[5:], "minutes": 0, "quizzes": 0, "avg_score": []}

    for a in attempts:
        if a.completed_at:
            d = a.completed_at.strftime("%Y-%m-%d")
            if d in daily_map:
                daily_map[d]["quizzes"] += 1
                daily_map[d]["minutes"] += round(a.elapsed_seconds / 60, 1)
                daily_map[d]["avg_score"].append(a.percentage)

    for s in sessions:
        if s.created_at:
            d = s.created_at.strftime("%Y-%m-%d")
            if d in daily_map:
                daily_map[d]["minutes"] += round(s.duration_seconds / 60, 1)

    daily_series = [
        {
            "label": v["label"],
            "minutes": round(v["minutes"], 1),
            "quizzes": v["quizzes"],
            "score": round(sum(v["avg_score"]) / len(v["avg_score"]), 1) if v["avg_score"] else 0,
        }
        for v in daily_map.values()
    ]

    # Recent activities
    recent_activities: list[dict[str, Any]] = []
    for doc in db.query(Document).order_by(Document.created_at.desc()).limit(5).all():
        recent_activities.append(
            {
                "type": "document",
                "title": f"Cours importé : {doc.original_filename}",
                "status": doc.analysis_status,
                "timestamp": doc.created_at.isoformat() if doc.created_at else "",
            }
        )
    for a in attempts[:5]:
        quiz = db.query(Quiz).filter(Quiz.id == a.quiz_id).first()
        recent_activities.append(
            {
                "type": "quiz",
                "title": f"QCM : {quiz.title if quiz else 'Quiz'} — {a.score_on_20:.1f}/20",
                "status": f"{a.percentage:.0f}%",
                "timestamp": a.completed_at.isoformat() if a.completed_at else "",
            }
        )
    recent_activities.sort(key=lambda x: x["timestamp"], reverse=True)

    return {
        "documents_count": doc_count,
        "subjects_count": subject_count,
        "flashcards_count": flashcard_count,
        "mastered_flashcards_count": mastered_flashcards,
        "due_flashcards_count": due_flashcards,
        "quizzes_completed_count": quiz_attempts_count,
        "total_study_seconds": total_study_seconds,
        "average_success_rate": avg_success_rate,
        "weak_topics": weak_topics,
        "best_subjects": best_subjects,
        "weakest_subjects": weakest_subjects,
        "daily_progression": daily_series,
        "recent_activities": recent_activities[:8],
    }
