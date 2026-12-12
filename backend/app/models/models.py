from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    organization = Column(String(255), default="Enterprise Workspace")
    role = Column(String(64), default="analyst")
    password_hash = Column(String(512), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(512), nullable=False)
    original_filename = Column(String(512), nullable=False)
    file_type = Column(String(32), nullable=False, index=True)
    mime_type = Column(String(128), nullable=False)
    file_size = Column(Integer, nullable=False)
    storage_path = Column(String(1024), nullable=False)
    sha256_hash = Column(String(64), nullable=False, index=True)
    category = Column(String(128), default="Other", index=True)
    classification_confidence = Column(Float, default=0.0)
    page_count = Column(Integer, default=0)
    processing_status = Column(String(64), default="queued", index=True)
    processing_progress = Column(Integer, default=0)
    current_stage = Column(String(128), default="File received")
    error_message = Column(Text, nullable=True)
    ocr_used = Column(Boolean, default=False)
    ocr_pages_count = Column(Integer, default=0)
    tables_count = Column(Integer, default=0)
    processing_time_ms = Column(Integer, default=0)
    summary = Column(Text, nullable=True)
    summary_mode = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = relationship("User", back_populates="documents")
    metadata_record = relationship("DocumentMetadata", back_populates="document", uselist=False, cascade="all, delete-orphan")
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan", order_by="DocumentPage.page_number")
    extracted_contents = relationship("ExtractedContent", back_populates="document", cascade="all, delete-orphan")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    processing_jobs = relationship("ProcessingJob", back_populates="document", cascade="all, delete-orphan", order_by="ProcessingJob.created_at.desc()")


class DocumentMetadata(Base):
    __tablename__ = "document_metadata"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), unique=True, nullable=False)
    title = Column(String(512), default="Unknown")
    author = Column(String(255), default="Unknown")
    organization = Column(String(255), default="Unknown")
    document_date = Column(String(128), default="Unknown")
    document_type = Column(String(128), default="Other")
    page_count = Column(Integer, default=0)
    entities = Column(JSON, default=dict)
    financial_amounts = Column(JSON, default=list)
    contract_dates = Column(JSON, default=list)
    parties_involved = Column(JSON, default=list)
    clauses = Column(JSON, default=list)
    raw_file_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("Document", back_populates="metadata_record")


class DocumentPage(Base):
    __tablename__ = "document_pages"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, nullable=False)
    section_title = Column(String(512), default="General")
    raw_text = Column(Text, default="")
    ocr_text = Column(Text, default="")
    combined_text = Column(Text, default="")
    is_scanned = Column(Boolean, default=False)
    ocr_confidence = Column(Float, nullable=True)
    tables_json = Column(JSON, default=list)
    word_count = Column(Integer, default=0)

    document = relationship("Document", back_populates="pages")


class ExtractedContent(Base):
    __tablename__ = "extracted_contents"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page_number = Column(Integer, default=1)
    content_type = Column(String(64), nullable=False)  # text, table, ocr, heading
    section_title = Column(String(512), default="General")
    content_text = Column(Text, nullable=False)
    structured_data = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("Document", back_populates="extracted_contents")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    chunk_uid = Column(String(128), unique=True, index=True, nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    document_name = Column(String(512), nullable=False)
    page_number = Column(Integer, default=1)
    section_title = Column(String(512), default="General")
    chunk_index = Column(Integer, default=0)
    chunk_type = Column(String(64), default="text")
    content = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    embedding_stored = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("Document", back_populates="chunks")


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_uid = Column(String(128), unique=True, index=True, nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(64), default="queued", index=True)
    progress = Column(Integer, default=0)
    current_stage = Column(String(128), default="File received")
    stages_log = Column(JSON, default=list)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document = relationship("Document", back_populates="processing_jobs")


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), default="New Document Intelligence Session")
    document_ids = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(32), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    citations = Column(JSON, default=list)
    evidence_sufficient = Column(Boolean, default=True)
    generation_mode = Column(String(64), default="local_grounded_fallback")
    confidence_score = Column(Float, default=0.0)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    session = relationship("ChatSession", back_populates="messages")


class DocumentComparison(Base):
    __tablename__ = "document_comparisons"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    document_ids = Column(JSON, nullable=False)
    summary = Column(JSON, default=dict)
    diff_details = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ContractAnalysisReport(Base):
    __tablename__ = "contract_analysis_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    version1_doc_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    version2_doc_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    version3_doc_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    comparison_table = Column(JSON, default=list)
    consolidated_report = Column(JSON, default=dict)
    generation_mode = Column(String(64), default="local_grounded_fallback")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    run_name = Column(String(255), nullable=False)
    total_questions = Column(Integer, default=0)
    answer_correctness = Column(Float, default=0.0)
    retrieval_relevance = Column(Float, default=0.0)
    citation_correctness = Column(Float, default=0.0)
    evidence_coverage = Column(Float, default=0.0)
    unsupported_answer_rate = Column(Float, default=0.0)
    avg_latency_ms = Column(Float, default=0.0)
    question_results = Column(JSON, default=list)
    generation_mode = Column(String(64), default="local_grounded_fallback")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
