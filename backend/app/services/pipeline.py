import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.models import (
    Document,
    DocumentChunk,
    DocumentMetadata,
    DocumentPage,
    ExtractedContent,
    ProcessingJob,
)
from app.services.analysis.classifier_metadata import classify_document, extract_metadata
from app.services.analysis.summarizer import summarize_document_pages
from app.services.processors.docx_processor import process_docx
from app.services.processors.image_processor import process_image
from app.services.processors.pdf_processor import process_pdf
from app.services.processors.xlsx_processor import process_xlsx
from app.services.rag.chunker import build_semantic_chunks
from app.services.rag.vector_store import get_vector_store


def _update_job_stage(
    db: Session,
    doc: Document,
    job: ProcessingJob,
    stage: str,
    progress: int,
    status: str = "processing",
    detail: str = "",
) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    log = list(job.stages_log or [])
    log.append({"stage": stage, "progress": progress, "timestamp": now_iso, "detail": detail})
    job.status = status
    job.progress = progress
    job.current_stage = stage
    job.stages_log = log
    doc.processing_status = status
    doc.processing_progress = progress
    doc.current_stage = stage
    db.commit()


def run_document_pipeline(document_id: int, job_uid: str) -> None:
    """Execute the full 10-stage multimodal document processing pipeline."""
    settings = get_settings()
    db: Session = SessionLocal()
    start_time = time.perf_counter()

    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        job = db.query(ProcessingJob).filter(ProcessingJob.job_uid == job_uid).first()
        if not doc or not job:
            return

        # Clean previous extracted artifacts if reprocessing
        db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).delete()
        db.query(ExtractedContent).filter(ExtractedContent.document_id == doc.id).delete()
        db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
        db.query(DocumentMetadata).filter(DocumentMetadata.document_id == doc.id).delete()
        db.commit()
        get_vector_store().delete_document(doc.id)

        # Stage 1: File received
        _update_job_stage(db, doc, job, "File received", 8, "processing", f"Queued {doc.original_filename}")

        # Stage 2: Document validation
        file_path = Path(doc.storage_path)
        if not file_path.exists() or file_path.stat().st_size == 0:
            raise FileNotFoundError("Uploaded file is missing or empty on storage disk.")
        ext = doc.file_type.lower().lstrip(".")
        if ext not in settings.allowed_extensions_list:
            raise ValueError(f"Unsupported file type: {ext}")
        _update_job_stage(db, doc, job, "Document validation", 18, "processing", f"Validated .{ext} ({doc.file_size} bytes)")

        # Stage 3, 4, 5: Multimodal extraction (Text, OCR, Tables)
        _update_job_stage(db, doc, job, "Text extraction", 30, "processing", f"Dispatching {ext.upper()} processor")

        if ext == "pdf":
            parsed = process_pdf(str(file_path))
        elif ext == "docx":
            parsed = process_docx(str(file_path))
        elif ext == "xlsx":
            parsed = process_xlsx(str(file_path))
        elif ext in {"png", "jpg", "jpeg", "tiff"}:
            parsed = process_image(str(file_path))
        else:
            raise ValueError(f"No processor registered for .{ext}")

        pages: List[Dict[str, Any]] = parsed.get("pages", [])
        ocr_pages_count = int(parsed.get("ocr_pages_count", 0))
        tables_count = int(parsed.get("tables_count", 0))
        _update_job_stage(
            db,
            doc,
            job,
            "OCR processing",
            45,
            "processing",
            f"OCR applied to {ocr_pages_count} page(s)" if parsed.get("ocr_used") else "Native text detected; OCR skipped where unnecessary",
        )

        _update_job_stage(
            db,
            doc,
            job,
            "Table extraction",
            56,
            "processing",
            f"Extracted {tables_count} structured table(s) across {len(pages)} page(s)/sheet(s)",
        )

        # Persist pages and extracted contents
        for p in pages:
            db.add(
                DocumentPage(
                    document_id=doc.id,
                    page_number=p["page_number"],
                    section_title=p["section_title"],
                    raw_text=p["raw_text"],
                    ocr_text=p["ocr_text"],
                    combined_text=p["combined_text"],
                    is_scanned=bool(p["is_scanned"]),
                    ocr_confidence=p.get("ocr_confidence"),
                    tables_json=p.get("tables", []),
                    word_count=int(p.get("word_count", 0)),
                )
            )
            if p["combined_text"]:
                db.add(
                    ExtractedContent(
                        document_id=doc.id,
                        page_number=p["page_number"],
                        content_type="ocr" if p["is_scanned"] else "text",
                        section_title=p["section_title"],
                        content_text=p["combined_text"],
                    )
                )
            for t in p.get("tables", []):
                db.add(
                    ExtractedContent(
                        document_id=doc.id,
                        page_number=p["page_number"],
                        content_type="table",
                        section_title=p["section_title"],
                        content_text=f"Table {t.get('table_index', 1)} ({t.get('row_count', 0)} rows)",
                        structured_data=t,
                    )
                )

        # Stage 6: Document classification & metadata extraction
        full_text = "\n\n".join(p.get("combined_text", "") for p in pages)
        category, confidence = classify_document(full_text, doc.original_filename)
        meta_dict = extract_metadata(pages, parsed.get("raw_file_metadata", {}), doc.original_filename, category)

        doc.category = category
        doc.classification_confidence = confidence
        doc.page_count = int(parsed.get("page_count", len(pages)))
        doc.ocr_used = bool(parsed.get("ocr_used", False))
        doc.ocr_pages_count = ocr_pages_count
        doc.tables_count = tables_count

        db.add(
            DocumentMetadata(
                document_id=doc.id,
                title=meta_dict["title"][:500],
                author=meta_dict["author"][:250],
                organization=meta_dict["organization"][:250],
                document_date=meta_dict["document_date"][:120],
                document_type=category,
                page_count=doc.page_count,
                entities=meta_dict["entities"],
                financial_amounts=meta_dict["financial_amounts"],
                contract_dates=meta_dict["contract_dates"],
                parties_involved=meta_dict["parties_involved"],
                clauses=meta_dict["clauses"],
                raw_file_metadata=meta_dict["raw_file_metadata"],
            )
        )
        _update_job_stage(db, doc, job, "Document classification", 68, "processing", f"Classified as {category} ({int(confidence*100)}%)")

        # Stage 7: Semantic chunking
        chunks = build_semantic_chunks(
            document_id=doc.id,
            document_name=doc.original_filename,
            pages=pages,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )
        for ch in chunks:
            db.add(
                DocumentChunk(
                    chunk_uid=ch["chunk_uid"],
                    document_id=doc.id,
                    document_name=ch["document_name"],
                    page_number=ch["page_number"],
                    section_title=ch["section_title"],
                    chunk_index=ch["chunk_index"],
                    chunk_type=ch["chunk_type"],
                    content=ch["content"],
                    token_count=ch["token_count"],
                    embedding_stored=True,
                )
            )
        _update_job_stage(db, doc, job, "Semantic chunking", 78, "processing", f"Generated {len(chunks)} semantic chunks")

        # Stage 8 & 9: Embedding generation + Vector DB storage
        _update_job_stage(db, doc, job, "Embedding generation", 88, "processing", f"Computing embeddings for {len(chunks)} chunks")
        store = get_vector_store()
        store.upsert_chunks(chunks)
        _update_job_stage(db, doc, job, "Vector database storage", 95, "processing", f"Stored in {store.vector_db_backend}")

        # Generate initial summary
        sum_res = summarize_document_pages(doc.id, doc.original_filename, pages, max_sentences=5)
        doc.summary = sum_res["summary"]
        doc.summary_mode = sum_res["generation_mode"]

        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        doc.processing_time_ms = elapsed_ms
        doc.error_message = None
        job.completed_at = datetime.now(timezone.utc)
        job.error_message = None
        _update_job_stage(db, doc, job, "Processing completed", 100, "completed", f"Completed in {elapsed_ms} ms")

    except Exception as exc:
        db.rollback()
        doc = db.query(Document).filter(Document.id == document_id).first()
        job = db.query(ProcessingJob).filter(ProcessingJob.job_uid == job_uid).first()
        err = f"{type(exc).__name__}: {exc}"
        if doc and job:
            log = list(job.stages_log or [])
            log.append(
                {
                    "stage": "Processing failed",
                    "progress": job.progress,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "detail": err,
                }
            )
            job.status = "failed"
            job.error_message = err
            job.stages_log = log
            job.completed_at = datetime.now(timezone.utc)
            doc.processing_status = "failed"
            doc.current_stage = "Processing failed"
            doc.error_message = err
            db.commit()
    finally:
        db.close()
