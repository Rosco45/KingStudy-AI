"""Document ingestion, PDF/DOCX/TXT extraction, Tesseract OCR, structure analysis, and chunking."""

import hashlib
import io
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Prevent Tesseract 5 OpenMP thread contention / hangs on Linux
os.environ.setdefault("OMP_THREAD_LIMIT", "1")

import fitz  # PyMuPDF
from PIL import Image
import pytesseract
from docx import Document as DocxDocument
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk, DocumentPage, Setting


def compute_file_hash(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def is_tesseract_available() -> bool:
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def get_installed_ocr_languages() -> list[str]:
    try:
        return sorted(pytesseract.get_languages(config=""))
    except Exception:
        return []


def _extract_headings_from_text(text: str) -> list[str]:
    headings: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s or len(s) > 110:
            continue
        if (
            re.match(r"^(chapitre|chapter|partie|section|module|thème|titre)\s+[\dIVXLCDM]+", s, re.I)
            or re.match(r"^\d+(\.\d+){0,3}[\)\.\s]+[A-ZÀ-ÖØ-Ý]", s)
            or (s.isupper() and 4 <= len(s) <= 80 and any(c.isalpha() for c in s))
        ):
            headings.append(s)
    return headings[:15]


def _extract_structured_metadata(pages_text: list[tuple[int, str, list[str]]]) -> dict[str, Any]:
    """Extract headings, definitions, dates, formulas, and examples heuristically from text."""
    headings: list[dict[str, Any]] = []
    definitions: list[dict[str, Any]] = []
    formulas: list[dict[str, Any]] = []
    dates: list[str] = []
    examples: list[dict[str, Any]] = []
    word_freq: dict[str, int] = {}

    stopwords = {
        "dans", "pour", "avec", "sans", "sous", "cette", "cest", "sont", "être", "avoir",
        "nous", "vous", "elles", "mais", "donc", "alors", "ainsi", "comme", "entre",
        "plus", "moins", "très", "tout", "tous", "toute", "toutes", "leur", "leurs",
        "elle", "il", "ils", "les", "des", "une", "par", "sur", "que", "qui", "quoi",
        "that", "this", "with", "from", "have", "been", "were", "they", "which", "their",
    }

    for page_num, text, page_headings in pages_text:
        for h in page_headings:
            headings.append({"page": page_num, "title": h})

        for line in text.splitlines():
            s = line.strip()
            if not s:
                continue
            # Definitions
            if re.match(r"^(définition|definition|on appelle|signifie)\s*[:\-]", s, re.I) or (
                ":" in s and 10 < len(s) < 260 and any(k in s.lower() for k in ("définit", "est un", "est une", "désigne", "correspond à"))
            ):
                if len(definitions) < 40:
                    definitions.append({"page": page_num, "text": s[:280]})

            # Examples
            if re.match(r"^(exemple|ex\.|par exemple|illustration)\s*[:\-]", s, re.I):
                if len(examples) < 30:
                    examples.append({"page": page_num, "text": s[:260]})

            # Formulas (LaTeX or math expressions with '=' and operators)
            if ("$" in s or ("=" in s and any(op in s for op in ("+", "-", "*", "/", "^", "√", "∑", "∫")))) and len(s) < 160:
                if len(formulas) < 30:
                    formulas.append({"page": page_num, "text": s})

        # Dates (years 1000-2099 or DD/MM/YYYY)
        for m in re.findall(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:1[0-9]{3}|20[0-9]{2}))\b", text):
            if m not in dates and len(dates) < 30:
                dates.append(m)

        # Key concepts (capitalized or frequent meaningful words >= 5 chars)
        for word in re.findall(r"\b[A-Za-zÀ-ÖØ-öø-ÿ]{5,}\b", text):
            lw = word.lower()
            if lw not in stopwords:
                word_freq[lw] = word_freq.get(lw, 0) + 1

    key_concepts = [w for w, _ in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:20]]

    return {
        "headings": headings[:50],
        "definitions": definitions,
        "formulas": formulas,
        "dates": dates,
        "examples": examples,
        "key_concepts": key_concepts,
    }


def _chunk_text(
    pages_text: list[tuple[int, str, list[str]]],
    chunk_size: int = 1200,
    overlap: int = 200,
) -> list[dict[str, Any]]:
    """Split document pages into overlapping coherent chunks while preserving page references."""
    chunks: list[dict[str, Any]] = []
    current_chapter = ""
    chunk_idx = 0

    for page_num, text, page_headings in pages_text:
        if page_headings:
            current_chapter = page_headings[0]
        cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
        if not cleaned:
            continue

        start = 0
        length = len(cleaned)
        while start < length:
            end = min(start + chunk_size, length)
            # Try to break at a sentence or paragraph boundary
            if end < length:
                boundary = max(
                    cleaned.rfind("\n\n", start, end),
                    cleaned.rfind(". ", start, end),
                    cleaned.rfind("\n", start, end),
                )
                if boundary > start + chunk_size // 2:
                    end = boundary + 1

            piece = cleaned[start:end].strip()
            if piece:
                chunks.append(
                    {
                        "chunk_index": chunk_idx,
                        "page_number": page_num,
                        "chapter_title": current_chapter,
                        "content": piece,
                        "token_estimate": max(1, len(piece) // 4),
                    }
                )
                chunk_idx += 1

            if end >= length:
                break
            start = max(start + 1, end - overlap)

    return chunks


def analyze_document_sync(db: Session, document_id: int, force: bool = False) -> Document:
    """
    Extract text page-by-page (PyMuPDF / DOCX / TXT), apply Tesseract OCR on sparse PDF pages,
    extract structure & metadata, and store coherent chunks locally.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise ValueError(f"Document {document_id} introuvable.")

    file_path = Path(doc.file_path)
    if not file_path.is_file():
        doc.analysis_status = "failed"
        doc.analysis_message = "Fichier source introuvable sur le disque."
        db.commit()
        return doc

    content_hash = compute_file_hash(file_path)
    if not force and doc.analysis_status == "completed" and doc.content_hash == content_hash and doc.pages:
        return doc

    setting = db.query(Setting).first()
    ocr_enabled = setting.ocr_enabled if setting else True
    ocr_languages = (setting.ocr_languages if setting else "fra+eng") or "fra+eng"
    tesseract_ok = is_tesseract_available() if ocr_enabled else False

    doc.analysis_status = "processing"
    doc.analysis_progress = 5
    doc.analysis_message = "Initialisation de l'extraction..."
    doc.content_hash = content_hash
    doc.ocr_used = False
    doc.ocr_quality_warning = ""
    db.commit()

    # Clear old pages/chunks if re-analyzing
    db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).delete()
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
    db.commit()

    extracted_pages: list[tuple[int, str, list[str], bool, float | None]] = []
    warnings: list[str] = []

    try:
        if doc.file_type == "pdf":
            pdf = fitz.open(str(file_path))
            total_pages = len(pdf)
            if total_pages == 0:
                raise ValueError("Le document PDF ne contient aucune page.")
            doc.page_count = total_pages
            db.commit()

            for i, page in enumerate(pdf):
                page_num = i + 1
                doc.analysis_message = f"Extraction page {page_num}/{total_pages}..."
                db.commit()

                raw_text = page.get_text("text") or ""
                is_ocr = False
                ocr_conf: float | None = None

                # Detect sparse/scanned pages (< 40 non-whitespace chars)
                if len(raw_text.strip()) < 40:
                    if ocr_enabled and tesseract_ok:
                        try:
                            doc.analysis_message = f"OCR page {page_num}/{total_pages}..."
                            db.commit()
                            pix = page.get_pixmap(dpi=150)
                            img = Image.open(io.BytesIO(pix.tobytes("png")))
                            ocr_data = pytesseract.image_to_data(
                                img,
                                lang=ocr_languages,
                                output_type=pytesseract.Output.DICT,
                                timeout=20,
                            )
                            confs = [
                                float(c)
                                for c in ocr_data.get("conf", [])
                                if str(c).lstrip("-").isdigit() and int(c) >= 0
                            ]
                            ocr_conf = round(sum(confs) / len(confs), 1) if confs else None
                            words = [w.strip() for w in ocr_data.get("text", []) if w and w.strip()]
                            ocr_text = " ".join(words)
                            if ocr_text:
                                raw_text = ocr_text
                                is_ocr = True
                                doc.ocr_used = True
                                if ocr_conf is not None and ocr_conf < 55.0:
                                    warnings.append(
                                        f"Page {page_num} : qualité OCR faible ({ocr_conf}%)."
                                    )
                        except Exception as ocr_exc:
                            warnings.append(f"Page {page_num} : échec OCR ({ocr_exc}).")
                    elif ocr_enabled and not tesseract_ok:
                        warnings.append(
                            "Pages scannées détectées mais Tesseract OCR n'est pas installé."
                        )

                headings = _extract_headings_from_text(raw_text)
                extracted_pages.append((page_num, raw_text, headings, is_ocr, ocr_conf))

                # Update progress periodically
                progress = 10 + int(((i + 1) / total_pages) * 60)
                doc.analysis_progress = min(progress, 70)
                db.commit()
            pdf.close()

        elif doc.file_type == "docx":
            word_doc = DocxDocument(str(file_path))
            paragraphs = [p.text for p in word_doc.paragraphs if p.text.strip()]
            # Group paragraphs into virtual pages (~2500 chars per page)
            virtual_pages: list[str] = []
            buf: list[str] = []
            buf_len = 0
            for p in paragraphs:
                buf.append(p)
                buf_len += len(p)
                if buf_len >= 2500:
                    virtual_pages.append("\n".join(buf))
                    buf, buf_len = [], 0
            if buf:
                virtual_pages.append("\n".join(buf))
            if not virtual_pages:
                virtual_pages = [""]

            doc.page_count = len(virtual_pages)
            for idx, page_text in enumerate(virtual_pages, start=1):
                headings = _extract_headings_from_text(page_text)
                extracted_pages.append((idx, page_text, headings, False, None))
            doc.analysis_progress = 70
            db.commit()

        elif doc.file_type == "txt":
            try:
                full_text = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                full_text = file_path.read_text(encoding="latin-1")

            # Split into virtual pages of ~3000 chars
            chunk_len = 3000
            virtual_pages = [
                full_text[i : i + chunk_len] for i in range(0, max(1, len(full_text)), chunk_len)
            ]
            doc.page_count = len(virtual_pages)
            for idx, page_text in enumerate(virtual_pages, start=1):
                headings = _extract_headings_from_text(page_text)
                extracted_pages.append((idx, page_text, headings, False, None))
            doc.analysis_progress = 70
            db.commit()

        # Save pages
        total_chars = 0
        pages_for_meta: list[tuple[int, str, list[str]]] = []
        for page_num, text, headings, is_ocr, ocr_conf in extracted_pages:
            total_chars += len(text.strip())
            pages_for_meta.append((page_num, text, headings))
            db.add(
                DocumentPage(
                    document_id=doc.id,
                    page_number=page_num,
                    text_content=text,
                    headings_json=json.dumps(headings, ensure_ascii=False),
                    is_ocr=is_ocr,
                    char_count=len(text.strip()),
                    ocr_confidence=ocr_conf,
                )
            )

        if total_chars < 30:
            warnings.append(
                "Le document contient très peu de texte exploitable (document vide, protégé ou image illisible)."
            )

        doc.analysis_progress = 80
        doc.analysis_message = "Identification des concepts et découpage en blocs..."
        db.commit()

        metadata = _extract_structured_metadata(pages_for_meta)
        doc.extracted_metadata_json = json.dumps(metadata, ensure_ascii=False)

        chunks = _chunk_text(pages_for_meta)
        for ch in chunks:
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=ch["chunk_index"],
                    page_number=ch["page_number"],
                    chapter_title=ch["chapter_title"],
                    content=ch["content"],
                    token_estimate=ch["token_estimate"],
                )
            )

        # Deduplicate warnings
        unique_warnings = list(dict.fromkeys(warnings))
        doc.ocr_quality_warning = " | ".join(unique_warnings[:5])
        doc.analysis_status = "completed"
        doc.analysis_progress = 100
        doc.analysis_message = (
            f"Analyse terminée : {doc.page_count} page(s), {len(chunks)} bloc(s) indexé(s)."
        )
        doc.analyzed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(doc)
        return doc

    except Exception as exc:
        doc.analysis_status = "failed"
        doc.analysis_progress = 0
        doc.analysis_message = f"Erreur d'analyse : {exc}"
        db.commit()
        return doc
