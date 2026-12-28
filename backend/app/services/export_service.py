"""Export services (PDF, CSV, Anki-compatible CSV, Markdown, JSON) and full local Backup/Restore."""

import csv
import io
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from sqlalchemy.orm import Session

from app.core.config import BACKUPS_DIR, DB_PATH, UPLOADS_DIR
from app.db.database import engine
from app.db.models import FlashcardDeck, Quiz, QuizAttempt, Summary


def render_text_to_pdf_bytes(title: str, lines: list[str]) -> bytes:
    """Render structured lines into a clean A4 PDF using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "KSTitle",
        parent=styles["Heading1"],
        fontSize=16,
        spaceAfter=14,
    )
    body_style = ParagraphStyle(
        "KSBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "KSHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=10,
        spaceAfter=6,
    )

    story = [Paragraph(escape(title), title_style), Spacer(1, 8)]
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 6))
        elif line.startswith("#"):
            clean = line.lstrip("#").strip()
            story.append(Paragraph(escape(clean), heading_style))
        else:
            story.append(Paragraph(escape(line), body_style))

    doc.build(story)
    return buffer.getvalue()


def export_summary_pdf(summary: Summary) -> bytes:
    lines = summary.content_markdown.splitlines()
    return render_text_to_pdf_bytes(summary.title, lines)


def export_quiz_pdf(quiz: Quiz) -> bytes:
    lines = [f"Type: {quiz.quiz_type.upper()} | Difficulté: {quiz.difficulty}", ""]
    for idx, q in enumerate(quiz.questions, start=1):
        lines.append(f"## Question {idx} (Page {q.source_page or '?'})")
        lines.append(q.question_text)
        for ans in q.answers:
            mark = "[✓]" if ans.is_correct else "[ ]"
            lines.append(f"  {mark} {ans.answer_text}")
        if q.reference_answer:
            lines.append(f"Réponse attendue : {q.reference_answer}")
        if q.explanation:
            lines.append(f"Explication : {q.explanation}")
        lines.append("")
    return render_text_to_pdf_bytes(quiz.title, lines)


def export_attempt_pdf(quiz: Quiz, attempt: QuizAttempt) -> bytes:
    lines = [
        f"Note : {attempt.score_on_20:.2f} / 20 ({attempt.percentage:.1f}%)",
        f"Bonnes réponses : {attempt.correct_count} | Mauvaises : {attempt.wrong_count} | Non répondues : {attempt.unanswered_count}",
        f"Temps écoulé : {attempt.elapsed_seconds}s",
        "",
    ]
    weak = json.loads(attempt.weak_topics_json or "[]")
    if weak:
        lines.append("## Notions à revoir")
        lines.append(", ".join(weak))
        lines.append("")

    lines.append("## Correction détaillée")
    for idx, q in enumerate(quiz.questions, start=1):
        lines.append(f"{idx}. {q.question_text} (Page {q.source_page or '?'})")
        correct_texts = [a.answer_text for a in q.answers if a.is_correct]
        if correct_texts:
            lines.append(f"Bonne(s) réponse(s) : {', '.join(correct_texts)}")
        elif q.reference_answer:
            lines.append(f"Réponse attendue : {q.reference_answer}")
        if q.explanation:
            lines.append(f"Explication : {q.explanation}")
        lines.append("")
    return render_text_to_pdf_bytes(f"Résultats — {quiz.title}", lines)


def export_deck_csv(deck: FlashcardDeck, anki_compatible: bool = False) -> str:
    output = io.StringIO()
    if anki_compatible:
        # Anki accepts semicolon or tab-separated without header, with tags column
        writer = csv.writer(output, delimiter=";")
        for card in deck.cards:
            tag = f"KingStudy::{deck.title.replace(' ', '_')}"
            writer.writerow([card.front, card.back, tag])
    else:
        writer = csv.writer(output)
        writer.writerow(["Recto", "Verso", "Page", "Difficulté", "Maîtrisée"])
        for card in deck.cards:
            writer.writerow([
                card.front,
                card.back,
                card.source_page or "",
                card.difficulty,
                "Oui" if card.mastered else "Non",
            ])
    return output.getvalue()


def create_backup_zip() -> Path:
    """Create a complete local ZIP archive containing the SQLite database and uploaded files."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUPS_DIR / f"kingstudy_backup_{timestamp}.zip"

    with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zf:
        if DB_PATH.exists():
            zf.write(DB_PATH, arcname="kingstudy.db")
        if UPLOADS_DIR.exists():
            for file_path in UPLOADS_DIR.rglob("*"):
                if file_path.is_file() and file_path.name != ".gitkeep":
                    zf.write(file_path, arcname=f"uploads/{file_path.relative_to(UPLOADS_DIR)}")
    return backup_path


def restore_backup_zip(zip_bytes: bytes) -> None:
    """Restore SQLite database and uploaded documents from a backup ZIP archive."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        if "kingstudy.db" not in names:
            raise ValueError("Archive de sauvegarde invalide : kingstudy.db manquant.")

        # Close active SQLAlchemy connections before overwriting SQLite file
        engine.dispose()

        with zf.open("kingstudy.db") as src, open(DB_PATH, "wb") as dst:
            shutil.copyfileobj(src, dst)

        for member in names:
            if member.startswith("uploads/") and not member.endswith("/"):
                rel = Path(member).relative_to("uploads")
                dest = (UPLOADS_DIR / rel).resolve()
                if UPLOADS_DIR.resolve() not in dest.parents:
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst)
