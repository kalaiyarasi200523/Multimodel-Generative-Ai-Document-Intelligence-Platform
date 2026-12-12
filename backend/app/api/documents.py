import hashlib
import mimetypes
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.models import Document, DocumentChunk, ProcessingJob, User
from app.schemas.schemas import DocumentDetailOut, DocumentOut, ProcessingJobOut, UploadResponse
from app.services.pipeline import run_document_pipeline
from app.services.rag.vector_store import get_vector_store

router = APIRouter(prefix="/api/documents", tags=["Documents"])

MAGIC_SIGNATURES = {
    "pdf": [b"%PDF"],
    "docx": [b"PK\x03\x04", b"PK\x05\x06"],
    "xlsx": [b"PK\x03\x04", b"PK\x05\x06"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "tiff": [b"II*\x00", b"MM\x00*"],
}


def _validate_file_bytes(ext: str, content: bytes) -> None:
    sigs = MAGIC_SIGNATURES.get(ext, [])
    if sigs and not any(content.startswith(s) for s in sigs):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File content does not match valid .{ext.upper()} signature.",
        )


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_documents(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    created_docs: List[Document] = []
    created_jobs: List[ProcessingJob] = []

    for upload in files:
        original_name = Path(upload.filename or "untitled").name
        if "." not in original_name:
            raise HTTPException(status_code=400, detail=f"File '{original_name}' has no extension.")
        ext = original_name.rsplit(".", 1)[-1].lower()
        if ext not in settings.allowed_extensions_list:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '.{ext}'. Allowed: {', '.join(settings.allowed_extensions_list)}.",
            )

        raw_bytes = await upload.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail=f"File '{original_name}' is empty.")
        if len(raw_bytes) > settings.max_file_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File '{original_name}' exceeds {settings.MAX_FILE_SIZE_MB} MB limit.",
            )

        _validate_file_bytes(ext, raw_bytes)

        safe_storage_name = f"{uuid.uuid4().hex}.{ext}"
        user_dir = Path(settings.UPLOAD_DIR) / f"user_{current_user.id}"
        user_dir.mkdir(parents=True, exist_ok=True)
        dest_path = user_dir / safe_storage_name
        dest_path.write_bytes(raw_bytes)

        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        mime_type = upload.content_type or mimetypes.guess_type(original_name)[0] or "application/octet-stream"

        doc = Document(
            owner_id=current_user.id,
            filename=safe_storage_name,
            original_filename=original_name,
            file_type=ext,
            mime_type=mime_type,
            file_size=len(raw_bytes),
            storage_path=str(dest_path),
            sha256_hash=sha256,
            processing_status="queued",
            processing_progress=5,
            current_stage="File received",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        job_uid = uuid.uuid4().hex
        job = ProcessingJob(
            job_uid=job_uid,
            document_id=doc.id,
            status="queued",
            progress=5,
            current_stage="File received",
            stages_log=[],
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        created_docs.append(doc)
        created_jobs.append(job)
        background_tasks.add_task(run_document_pipeline, doc.id, job_uid)

    return UploadResponse(
        documents=[DocumentOut.model_validate(d) for d in created_docs],
        jobs=[ProcessingJobOut.model_validate(j) for j in created_jobs],
    )


@router.get("", response_model=List[DocumentOut])
def list_documents(
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    file_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Document)
        .options(joinedload(Document.metadata_record))
        .filter(Document.owner_id == current_user.id)
    )
    if q:
        query = query.filter(Document.original_filename.ilike(f"%{q.strip()}%"))
    if category and category != "All":
        query = query.filter(Document.category == category)
    if file_type and file_type != "All":
        query = query.filter(Document.file_type == file_type.lower())
    if status_filter and status_filter != "All":
        query = query.filter(Document.processing_status == status_filter)

    docs = query.order_by(Document.created_at.desc()).all()
    return [DocumentOut.model_validate(d) for d in docs]


@router.get("/jobs", response_model=List[ProcessingJobOut])
def list_jobs(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(ProcessingJob)
        .join(Document, ProcessingJob.document_id == Document.id)
        .filter(Document.owner_id == current_user.id)
        .order_by(ProcessingJob.created_at.desc())
        .limit(limit)
        .all()
    )
    return [ProcessingJobOut.model_validate(j) for j in jobs]


@router.get("/jobs/{job_uid}", response_model=ProcessingJobOut)
def get_job_status(
    job_uid: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(ProcessingJob)
        .join(Document, ProcessingJob.document_id == Document.id)
        .filter(ProcessingJob.job_uid == job_uid, Document.owner_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Processing job not found.")
    return ProcessingJobOut.model_validate(job)


@router.get("/{doc_id}", response_model=DocumentDetailOut)
def get_document_detail(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(Document)
        .options(
            joinedload(Document.metadata_record),
            joinedload(Document.pages),
            joinedload(Document.processing_jobs),
        )
        .filter(Document.id == doc_id, Document.owner_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    chunks_count = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).count()
    latest_job = doc.processing_jobs[0] if doc.processing_jobs else None

    base = DocumentOut.model_validate(doc).model_dump()
    return DocumentDetailOut(
        **base,
        pages=doc.pages,
        chunks_count=chunks_count,
        latest_job=ProcessingJobOut.model_validate(latest_job) if latest_job else None,
    )


@router.post("/{doc_id}/reprocess", response_model=ProcessingJobOut)
def reprocess_document(
    doc_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    job_uid = uuid.uuid4().hex
    job = ProcessingJob(
        job_uid=job_uid,
        document_id=doc.id,
        status="queued",
        progress=5,
        current_stage="File received",
        stages_log=[],
    )
    doc.processing_status = "queued"
    doc.processing_progress = 5
    doc.current_stage = "File received"
    doc.error_message = None
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(run_document_pipeline, doc.id, job_uid)
    return ProcessingJobOut.model_validate(job)


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    path = Path(doc.storage_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored file missing on disk.")
    return FileResponse(path=str(path), filename=doc.original_filename, media_type=doc.mime_type)


@router.get("/{doc_id}/preview")
def preview_document_file(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    path = Path(doc.storage_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored file missing on disk.")
    return FileResponse(
        path=str(path),
        media_type=doc.mime_type,
        headers={"Content-Disposition": f'inline; filename="{doc.original_filename}"'},
    )


@router.delete("/{doc_id}", status_code=status.HTTP_200_OK)
def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    file_path = Path(doc.storage_path)
    get_vector_store().delete_document(doc.id)
    db.delete(doc)
    db.commit()

    if file_path.exists():
        try:
            file_path.unlink()
        except Exception:
            pass

    return {"deleted": True, "document_id": doc_id}
