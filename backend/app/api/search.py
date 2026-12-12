from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.models import Document, DocumentChunk, User
from app.schemas.schemas import SearchRequest
from app.services.rag.vector_store import get_vector_store

router = APIRouter(prefix="/api/search", tags=["Search & Discovery"])


@router.post("/query")
def search_documents(
    payload: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc_query = (
        db.query(Document)
        .options(joinedload(Document.metadata_record))
        .filter(Document.owner_id == current_user.id, Document.processing_status == "completed")
    )
    if payload.category and payload.category != "All":
        doc_query = doc_query.filter(Document.category == payload.category)
    if payload.document_ids:
        doc_query = doc_query.filter(Document.id.in_(payload.document_ids))

    candidate_docs = doc_query.all()

    # Optional date / entity filtering
    filtered_docs: List[Document] = []
    entity_q = (payload.entity or "").strip().lower()
    for d in candidate_docs:
        created_iso = d.created_at.date().isoformat()
        if payload.date_from and created_iso < payload.date_from:
            continue
        if payload.date_to and created_iso > payload.date_to:
            continue
        if entity_q:
            meta = d.metadata_record
            blob = " ".join(
                [
                    meta.organization if meta else "",
                    " ".join((meta.parties_involved or []) if meta else []),
                    " ".join((meta.entities or {}).get("organizations", []) if meta else []),
                    " ".join((meta.entities or {}).get("people", []) if meta else []),
                ]
            ).lower()
            if entity_q not in blob:
                continue
        filtered_docs.append(d)

    allowed_ids = [d.id for d in filtered_docs]
    doc_lookup = {d.id: d for d in filtered_docs}

    if not allowed_ids:
        return {"results": [], "total": 0, "mode": payload.mode}

    q_text = payload.query.strip()
    if not q_text:
        # Return matching document summaries when browsing by filter
        return {
            "results": [
                {
                    "document_id": d.id,
                    "document_name": d.original_filename,
                    "category": d.category,
                    "file_type": d.file_type,
                    "page_number": 1,
                    "section_title": "Document Overview",
                    "snippet": d.summary or "Processed document ready for exploration.",
                    "score": 1.0,
                    "match_type": "metadata_filter",
                    "created_at": d.created_at.isoformat(),
                }
                for d in filtered_docs[: payload.top_k]
            ],
            "total": len(filtered_docs),
            "mode": "filter",
        }

    results: List[Dict[str, Any]] = []
    seen_keys = set()

    # 1. Name matches
    q_lower = q_text.lower()
    for d in filtered_docs:
        if q_lower in d.original_filename.lower():
            key = (d.id, 1, "filename")
            seen_keys.add(key)
            results.append(
                {
                    "document_id": d.id,
                    "document_name": d.original_filename,
                    "category": d.category,
                    "file_type": d.file_type,
                    "page_number": 1,
                    "section_title": "Filename Match",
                    "snippet": d.summary or d.original_filename,
                    "score": 0.99,
                    "match_type": "filename",
                    "created_at": d.created_at.isoformat(),
                }
            )

    # 2. Keyword SQL match when mode is keyword or hybrid
    if payload.mode in {"keyword", "hybrid"}:
        kw_chunks = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id.in_(allowed_ids), DocumentChunk.content.ilike(f"%{q_text}%"))
            .limit(payload.top_k)
            .all()
        )
        for ch in kw_chunks:
            d = doc_lookup.get(ch.document_id)
            if not d:
                continue
            key = (ch.document_id, ch.page_number, ch.chunk_uid)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            results.append(
                {
                    "document_id": d.id,
                    "document_name": d.original_filename,
                    "category": d.category,
                    "file_type": d.file_type,
                    "page_number": ch.page_number,
                    "section_title": ch.section_title,
                    "snippet": ch.content[:360] + ("..." if len(ch.content) > 360 else ""),
                    "score": 0.92,
                    "match_type": "keyword",
                    "created_at": d.created_at.isoformat(),
                }
            )

    # 3. Semantic / Vector search when mode is semantic or hybrid
    if payload.mode in {"semantic", "hybrid"}:
        vec_hits = get_vector_store().query(q_text, top_k=payload.top_k, document_ids=allowed_ids)
        for hit in vec_hits:
            d = doc_lookup.get(hit["document_id"])
            if not d:
                continue
            key = (hit["document_id"], hit["page_number"], hit["chunk_uid"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            results.append(
                {
                    "document_id": d.id,
                    "document_name": d.original_filename,
                    "category": d.category,
                    "file_type": d.file_type,
                    "page_number": hit["page_number"],
                    "section_title": hit["section_title"],
                    "snippet": hit["content"][:360] + ("..." if len(hit["content"]) > 360 else ""),
                    "score": hit["score"],
                    "match_type": "semantic",
                    "created_at": d.created_at.isoformat(),
                }
            )

    results.sort(key=lambda r: r["score"], reverse=True)
    return {
        "results": results[: payload.top_k],
        "total": len(results),
        "mode": payload.mode,
    }
