import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api import analysis, analytics, auth, chat, documents, search, settings as settings_api
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.models import Document, ProcessingJob
from app.services.processors.ocr_engine import get_ocr_backend_name
from app.services.rag.vector_store import get_vector_store

app_settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    app_settings.ensure_directories()
    init_db()
    get_vector_store()
    yield


app = FastAPI(
    title=app_settings.APP_NAME,
    version="1.0.0",
    description="Enterprise Multimodal Generative AI Document Intelligence Platform with OCR, RAG, Comparison, and 3-Version Contract Intelligence.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(analysis.router)
app.include_router(search.router)
app.include_router(analytics.router)
app.include_router(settings_api.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    store = get_vector_store()
    return {
        "status": "healthy",
        "service": "DocuSphere AI Backend",
        "vector_db": store.vector_db_backend,
        "embeddings": store.embedding_backend,
        "ocr_engine": get_ocr_backend_name(),
    }


@app.websocket("/ws/jobs")
async def jobs_websocket(websocket: WebSocket, token: str = ""):
    await websocket.accept()
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", 0))
    except Exception:
        await websocket.close(code=1008)
        return

    try:
        while True:
            db = SessionLocal()
            try:
                jobs = (
                    db.query(ProcessingJob)
                    .join(Document, ProcessingJob.document_id == Document.id)
                    .filter(Document.owner_id == user_id)
                    .order_by(ProcessingJob.created_at.desc())
                    .limit(15)
                    .all()
                )
                data = [
                    {
                        "job_uid": j.job_uid,
                        "document_id": j.document_id,
                        "status": j.status,
                        "progress": j.progress,
                        "current_stage": j.current_stage,
                        "error_message": j.error_message,
                    }
                    for j in jobs
                ]
            finally:
                db.close()
            await websocket.send_json({"jobs": data})
            await asyncio.sleep(1.5)
    except WebSocketDisconnect:
        return
    except Exception:
        return
