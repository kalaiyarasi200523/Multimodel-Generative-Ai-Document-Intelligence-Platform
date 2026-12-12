from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# --- Auth Schemas ---
class UserRegister(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=255)
    organization: str = Field(default="Enterprise Workspace", max_length=255)


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    organization: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Document & Metadata Schemas ---
class DocumentMetadataOut(BaseModel):
    title: str
    author: str
    organization: str
    document_date: str
    document_type: str
    page_count: int
    entities: Dict[str, Any] = Field(default_factory=dict)
    financial_amounts: List[str] = Field(default_factory=list)
    contract_dates: List[str] = Field(default_factory=list)
    parties_involved: List[str] = Field(default_factory=list)
    clauses: List[Dict[str, Any]] = Field(default_factory=list)
    raw_file_metadata: Dict[str, Any] = Field(default_factory=dict)

    model_config = {"from_attributes": True}


class DocumentPageOut(BaseModel):
    page_number: int
    section_title: str
    raw_text: str
    ocr_text: str
    combined_text: str
    is_scanned: bool
    ocr_confidence: Optional[float] = None
    tables_json: List[Any] = Field(default_factory=list)
    word_count: int

    model_config = {"from_attributes": True}


class ProcessingJobOut(BaseModel):
    job_uid: str
    document_id: int
    status: str
    progress: int
    current_stage: str
    stages_log: List[Dict[str, Any]] = Field(default_factory=list)
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DocumentOut(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_type: str
    mime_type: str
    file_size: int
    category: str
    classification_confidence: float
    page_count: int
    processing_status: str
    processing_progress: int
    current_stage: str
    error_message: Optional[str] = None
    ocr_used: bool
    ocr_pages_count: int
    tables_count: int
    processing_time_ms: int
    summary: Optional[str] = None
    summary_mode: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    metadata_record: Optional[DocumentMetadataOut] = None

    model_config = {"from_attributes": True}


class DocumentDetailOut(DocumentOut):
    pages: List[DocumentPageOut] = Field(default_factory=list)
    chunks_count: int = 0
    latest_job: Optional[ProcessingJobOut] = None


class UploadResponse(BaseModel):
    documents: List[DocumentOut]
    jobs: List[ProcessingJobOut]


# --- RAG & Chat Schemas ---
class CitationOut(BaseModel):
    document_id: int
    document_name: str
    page_number: int
    section_title: str
    chunk_id: str
    excerpt: str
    score: float
    chunk_type: str = "text"


class ChatAskRequest(BaseModel):
    session_id: Optional[int] = None
    question: str = Field(..., min_length=2, max_length=2000)
    document_ids: Optional[List[int]] = None
    top_k: int = Field(default=6, ge=1, le=20)


class ChatMessageOut(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    citations: List[CitationOut] = Field(default_factory=list)
    evidence_sufficient: bool = True
    generation_mode: str = "local_grounded_fallback"
    confidence_score: float = 0.0
    latency_ms: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionOut(BaseModel):
    id: int
    title: str
    document_ids: List[int] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


# --- Analysis & Summarization Schemas ---
class SummarizeRequest(BaseModel):
    max_sentences: int = Field(default=6, ge=2, le=20)


class SummarizeResponse(BaseModel):
    document_id: int
    document_name: str
    summary: str
    key_points: List[str]
    generation_mode: str
    citations: List[CitationOut]


class ExtractionResponse(BaseModel):
    document_id: int
    document_name: str
    category: str
    classification_confidence: float
    metadata: DocumentMetadataOut
    tables_count: int
    ocr_pages_count: int


# --- Comparison & Contract Intelligence Schemas ---
class CompareDocumentsRequest(BaseModel):
    document_ids: List[int] = Field(..., min_length=2, max_length=5)
    title: Optional[str] = None


class DocumentComparisonOut(BaseModel):
    id: int
    title: str
    document_ids: List[int]
    summary: Dict[str, Any]
    diff_details: Dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class ContractThreeVersionRequest(BaseModel):
    version1_doc_id: int
    version2_doc_id: int
    version3_doc_id: int
    title: Optional[str] = "Three-Version Business Agreement Analysis"


class ContractAnalysisOut(BaseModel):
    id: int
    title: str
    version1_doc_id: Optional[int]
    version2_doc_id: Optional[int]
    version3_doc_id: Optional[int]
    comparison_table: List[Dict[str, Any]]
    consolidated_report: Dict[str, Any]
    generation_mode: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Search Schemas ---
class SearchRequest(BaseModel):
    query: str = ""
    mode: str = Field(default="hybrid")  # hybrid | semantic | keyword
    category: Optional[str] = None
    entity: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    document_ids: Optional[List[int]] = None
    top_k: int = Field(default=15, ge=1, le=50)


# --- Evaluation Schemas ---
class EvalTestCase(BaseModel):
    question: str = Field(..., min_length=3)
    expected_keywords: List[str] = Field(default_factory=list)
    expected_document_id: Optional[int] = None
    expected_page_number: Optional[int] = None
    should_be_unanswerable: bool = False


class EvalRunRequest(BaseModel):
    run_name: str = Field(default="RAG Quality & Hallucination Evaluation")
    document_ids: Optional[List[int]] = None
    test_cases: List[EvalTestCase] = Field(default_factory=list)
    auto_generate_from_docs: bool = True


class EvaluationResultOut(BaseModel):
    id: int
    run_name: str
    total_questions: int
    answer_correctness: float
    retrieval_relevance: float
    citation_correctness: float
    evidence_coverage: float
    unsupported_answer_rate: float
    avg_latency_ms: float
    question_results: List[Dict[str, Any]]
    generation_mode: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Settings Schemas ---
class LLMSettingsOut(BaseModel):
    llm_provider: str
    openai_model: str
    openai_base_url: str
    gemini_model: str
    ollama_base_url: str
    ollama_model: str
    openai_configured: bool
    gemini_configured: bool
    embedding_backend: str
    vector_db_backend: str
    ocr_backend: str


class LLMSettingsUpdate(BaseModel):
    llm_provider: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None
    openai_model: Optional[str] = None
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = None
    ollama_base_url: Optional[str] = None
    ollama_model: Optional[str] = None
