from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import LLMSettingsOut, LLMSettingsUpdate
from app.services.processors.ocr_engine import get_ocr_backend_name
from app.services.rag.llm_client import get_runtime_llm_config
from app.services.rag.vector_store import get_vector_store

router = APIRouter(prefix="/api/settings", tags=["Settings & Health"])


@router.get("/llm", response_model=LLMSettingsOut)
def get_llm_settings(_current_user: User = Depends(get_current_user)):
    cfg = get_runtime_llm_config()
    store = get_vector_store()
    return LLMSettingsOut(
        llm_provider=cfg.llm_provider,
        openai_model=cfg.openai_model,
        openai_base_url=cfg.openai_base_url,
        gemini_model=cfg.gemini_model,
        ollama_base_url=cfg.ollama_base_url,
        ollama_model=cfg.ollama_model,
        openai_configured=bool(cfg.openai_api_key),
        gemini_configured=bool(cfg.gemini_api_key),
        embedding_backend=store.embedding_backend,
        vector_db_backend=store.vector_db_backend,
        ocr_backend=get_ocr_backend_name(),
    )


@router.put("/llm", response_model=LLMSettingsOut)
def update_llm_settings(
    payload: LLMSettingsUpdate,
    _current_user: User = Depends(get_current_user),
):
    cfg = get_runtime_llm_config()
    if payload.llm_provider is not None:
        cfg.llm_provider = payload.llm_provider.strip().lower()
    if payload.openai_api_key is not None and payload.openai_api_key.strip():
        cfg.openai_api_key = payload.openai_api_key.strip()
    if payload.openai_base_url is not None:
        cfg.openai_base_url = payload.openai_base_url.strip()
    if payload.openai_model is not None:
        cfg.openai_model = payload.openai_model.strip()
    if payload.gemini_api_key is not None and payload.gemini_api_key.strip():
        cfg.gemini_api_key = payload.gemini_api_key.strip()
    if payload.gemini_model is not None:
        cfg.gemini_model = payload.gemini_model.strip()
    if payload.ollama_base_url is not None:
        cfg.ollama_base_url = payload.ollama_base_url.strip()
    if payload.ollama_model is not None:
        cfg.ollama_model = payload.ollama_model.strip()

    store = get_vector_store()
    return LLMSettingsOut(
        llm_provider=cfg.llm_provider,
        openai_model=cfg.openai_model,
        openai_base_url=cfg.openai_base_url,
        gemini_model=cfg.gemini_model,
        ollama_base_url=cfg.ollama_base_url,
        ollama_model=cfg.ollama_model,
        openai_configured=bool(cfg.openai_api_key),
        gemini_configured=bool(cfg.gemini_api_key),
        embedding_backend=store.embedding_backend,
        vector_db_backend=store.vector_db_backend,
        ocr_backend=get_ocr_backend_name(),
    )
