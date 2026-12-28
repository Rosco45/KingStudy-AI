"""Local RAG service: chunk embedding, semantic + lexical retrieval, and page citation."""

import json
import math
import re
from typing import Any
import numpy as np
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk
from app.providers.base import AIProvider


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-ZÀ-ÖØ-öø-ÿ0-9]{3,}", text.lower())


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


async def ensure_document_embeddings(
    db: Session, document_id: int, provider: AIProvider
) -> int:
    """Compute and store embeddings for chunks lacking them, if provider supports embed()."""
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )
    missing = [c for c in chunks if not c.embedding_json or c.embedding_json == "[]"]
    if not missing:
        return 0

    batch_size = 16
    updated = 0
    for i in range(0, len(missing), batch_size):
        batch = missing[i : i + batch_size]
        vectors = await provider.embed([c.content for c in batch])
        if not vectors or len(vectors) != len(batch):
            break
        for chunk, vec in zip(batch, vectors):
            chunk.embedding_json = json.dumps(vec)
            updated += 1
        db.commit()
    return updated


async def retrieve_relevant_chunks(
    db: Session,
    document_ids: list[int],
    query: str,
    provider: AIProvider | None = None,
    top_k: int = 5,
    chapter_filter: str | None = None,
) -> list[dict[str, Any]]:
    """
    Retrieve the top_k most relevant chunks from the selected documents.
    Combines vector cosine similarity (when embeddings exist) with BM25-style lexical overlap.
    """
    if not document_ids:
        return []

    q = (
        db.query(DocumentChunk, Document.original_filename)
        .join(Document, Document.id == DocumentChunk.document_id)
        .filter(DocumentChunk.document_id.in_(document_ids))
    )
    if chapter_filter:
        q = q.filter(DocumentChunk.chapter_title.ilike(f"%{chapter_filter}%"))

    rows = q.all()
    if not rows:
        return []

    query_vec: list[float] = []
    if provider is not None:
        vecs = await provider.embed([query])
        if vecs:
            query_vec = vecs[0]

    query_tokens = set(_tokenize(query))
    scored: list[tuple[float, DocumentChunk, str]] = []

    for chunk, filename in rows:
        lexical_score = 0.0
        if query_tokens:
            chunk_tokens = _tokenize(chunk.content)
            if chunk_tokens:
                overlap = sum(1 for t in chunk_tokens if t in query_tokens)
                lexical_score = overlap / math.sqrt(len(chunk_tokens) + 1)

        vec_score = 0.0
        if query_vec and chunk.embedding_json and chunk.embedding_json != "[]":
            try:
                c_vec = json.loads(chunk.embedding_json)
                vec_score = max(0.0, _cosine_similarity(query_vec, c_vec))
            except Exception:
                vec_score = 0.0

        total_score = (0.7 * vec_score + 0.3 * lexical_score) if vec_score > 0 else lexical_score
        scored.append((total_score, chunk, filename))

    scored.sort(key=lambda item: item[0], reverse=True)
    selected = scored[:top_k]

    # If all scores are 0 (e.g. broad summary question), return evenly spaced chunks
    if selected and selected[0][0] == 0.0:
        step = max(1, len(rows) // top_k)
        selected = [(0.1, rows[i][0], rows[i][1]) for i in range(0, len(rows), step)][:top_k]

    return [
        {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": filename,
            "page_number": chunk.page_number,
            "chapter_title": chunk.chapter_title,
            "content": chunk.content,
            "score": round(score, 4),
        }
        for score, chunk, filename in selected
    ]
