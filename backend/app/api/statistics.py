"""Dashboard & detailed study statistics endpoints."""

import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.stats_service import compute_dashboard_statistics

router = APIRouter(prefix="/statistics", tags=["Statistics"])


@router.get("")
def get_statistics(db: Session = Depends(get_db)):
    return compute_dashboard_statistics(db)


@router.get("/export")
def export_statistics_csv(db: Session = Depends(get_db)):
    stats = compute_dashboard_statistics(db)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Métrique", "Valeur"])
    writer.writerow(["Documents importés", stats["documents_count"]])
    writer.writerow(["Matières", stats["subjects_count"]])
    writer.writerow(["Flashcards générées", stats["flashcards_count"]])
    writer.writerow(["Flashcards maîtrisées", stats["mastered_flashcards_count"]])
    writer.writerow(["QCM effectués", stats["quizzes_completed_count"]])
    writer.writerow(["Temps total de révision (secondes)", stats["total_study_seconds"]])
    writer.writerow(["Taux moyen de réussite (%)", stats["average_success_rate"]])
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="kingstudy_statistics.csv"'},
    )
