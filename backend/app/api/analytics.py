from collections import Counter, defaultdict
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.models import (
    ChatMessage,
    ChatSession,
    ContractAnalysisReport,
    Document,
    DocumentComparison,
    DocumentPage,
    EvaluationResult,
    ProcessingJob,
    User,
)
from app.schemas.schemas import EvalRunRequest, EvaluationResultOut
from app.services.evaluation.evaluator import (
    generate_grounded_test_cases_from_docs,
    run_rag_evaluation,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Evaluation"])


@router.get("/dashboard")
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(Document)
        .filter(Document.owner_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    total_docs = len(docs)
    processed_docs = sum(1 for d in docs if d.processing_status == "completed")
    waiting_docs = sum(1 for d in docs if d.processing_status in {"queued", "processing"})
    failed_docs = sum(1 for d in docs if d.processing_status == "failed")
    finished_docs = processed_docs + failed_docs
    success_rate = round((processed_docs / finished_docs) * 100, 1) if finished_docs > 0 else None

    total_pages = sum(d.page_count or 0 for d in docs if d.processing_status == "completed")
    ocr_pages = sum(d.ocr_pages_count or 0 for d in docs if d.processing_status == "completed")
    total_tables = sum(d.tables_count or 0 for d in docs if d.processing_status == "completed")
    proc_times = [d.processing_time_ms for d in docs if d.processing_status == "completed" and d.processing_time_ms > 0]
    avg_proc_ms = round(sum(proc_times) / len(proc_times), 1) if proc_times else None

    # AI Queries completed
    assistant_msgs = (
        db.query(ChatMessage)
        .join(ChatSession, ChatMessage.session_id == ChatSession.id)
        .filter(ChatSession.user_id == current_user.id, ChatMessage.role == "assistant")
        .order_by(ChatMessage.created_at.desc())
        .all()
    )
    ai_queries_count = len(assistant_msgs)
    grounded_queries = sum(1 for m in assistant_msgs if m.evidence_sufficient)
    citation_coverage_live = (
        round((sum(1 for m in assistant_msgs if (m.citations or [])) / ai_queries_count) * 100, 1)
        if ai_queries_count > 0
        else None
    )

    # Category & File Type distributions
    cat_counts = Counter(d.category for d in docs)
    type_counts = Counter(d.file_type.upper() for d in docs)

    # OCR average confidence from real processed pages
    doc_ids = [d.id for d in docs]
    ocr_conf_values: List[float] = []
    if doc_ids:
        ocr_pages_rows = (
            db.query(DocumentPage)
            .filter(DocumentPage.document_id.in_(doc_ids), DocumentPage.is_scanned.is_(True), DocumentPage.ocr_confidence.isnot(None))
            .all()
        )
        ocr_conf_values = [float(p.ocr_confidence) for p in ocr_pages_rows if p.ocr_confidence is not None]
    avg_ocr_confidence = round((sum(ocr_conf_values) / len(ocr_conf_values)) * 100, 1) if ocr_conf_values else None

    # Daily AI usage & document uploads timeseries from actual DB records
    daily_usage: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"date": "", "documents": 0, "queries": 0})
    for d in docs:
        day = d.created_at.date().isoformat()
        daily_usage[day]["date"] = day
        daily_usage[day]["documents"] += 1
    for m in assistant_msgs:
        day = m.created_at.date().isoformat()
        daily_usage[day]["date"] = day
        daily_usage[day]["queries"] += 1
    usage_series = sorted(daily_usage.values(), key=lambda x: x["date"])[-14:]

    # Recent activity from real jobs, chats, comparisons, contracts
    recent_activity: List[Dict[str, Any]] = []
    for d in docs[:6]:
        recent_activity.append(
            {
                "id": f"doc-{d.id}",
                "type": "document",
                "title": d.original_filename,
                "status": d.processing_status,
                "detail": f"{d.category} • {d.page_count} page(s) • {d.current_stage}",
                "timestamp": d.updated_at.isoformat(),
            }
        )
    for m in assistant_msgs[:4]:
        recent_activity.append(
            {
                "id": f"msg-{m.id}",
                "type": "chat",
                "title": "AI Grounded Query",
                "status": "completed" if m.evidence_sufficient else "insufficient_evidence",
                "detail": f"{len(m.citations or [])} citation(s) • {m.latency_ms} ms • {m.generation_mode}",
                "timestamp": m.created_at.isoformat(),
            }
        )
    recent_activity.sort(key=lambda x: x["timestamp"], reverse=True)

    comparisons_count = db.query(DocumentComparison).filter(DocumentComparison.user_id == current_user.id).count()
    contracts_count = db.query(ContractAnalysisReport).filter(ContractAnalysisReport.user_id == current_user.id).count()
    latest_eval = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.user_id == current_user.id)
        .order_by(EvaluationResult.created_at.desc())
        .first()
    )

    return {
        "kpis": {
            "total_documents": total_docs,
            "documents_processed": processed_docs,
            "documents_waiting": waiting_docs,
            "documents_failed": failed_docs,
            "processing_success_rate": success_rate,
            "total_pages_analyzed": total_pages,
            "ocr_pages_analyzed": ocr_pages,
            "tables_extracted": total_tables,
            "ai_queries_completed": ai_queries_count,
            "grounded_queries_count": grounded_queries,
            "live_citation_coverage": citation_coverage_live,
            "avg_processing_time_ms": avg_proc_ms,
            "avg_ocr_confidence_pct": avg_ocr_confidence,
            "comparisons_count": comparisons_count,
            "contract_analyses_count": contracts_count,
        },
        "category_distribution": [{"name": k, "value": v} for k, v in cat_counts.items()],
        "file_type_distribution": [{"name": k, "value": v} for k, v in type_counts.items()],
        "ai_usage_series": usage_series,
        "recent_activity": recent_activity[:10],
        "latest_evaluation": EvaluationResultOut.model_validate(latest_eval) if latest_eval else None,
    }


@router.get("/evaluation/sample-cases")
def get_auto_sample_cases(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(Document)
        .options(joinedload(Document.pages))
        .filter(Document.owner_id == current_user.id, Document.processing_status == "completed")
        .order_by(Document.created_at.desc())
        .limit(5)
        .all()
    )
    if not docs:
        return {"test_cases": [], "message": "Upload and process at least one document to generate grounded evaluation cases."}
    pages_by_doc = {d.id: d.pages for d in docs}
    cases = generate_grounded_test_cases_from_docs(docs, pages_by_doc)
    return {"test_cases": cases}


@router.post("/evaluation/run", response_model=EvaluationResultOut)
def run_evaluation_suite(
    payload: EvalRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs_q = db.query(Document).options(joinedload(Document.pages)).filter(
        Document.owner_id == current_user.id,
        Document.processing_status == "completed",
    )
    if payload.document_ids:
        docs_q = docs_q.filter(Document.id.in_(payload.document_ids))
    docs = docs_q.all()
    if not docs:
        raise HTTPException(status_code=400, detail="No processed documents available to run evaluation against.")

    cases = [c.model_dump() for c in payload.test_cases]
    if not cases and payload.auto_generate_from_docs:
        pages_by_doc = {d.id: d.pages for d in docs}
        cases = generate_grounded_test_cases_from_docs(docs, pages_by_doc)

    if not cases:
        raise HTTPException(status_code=400, detail="Provide at least one test case or enable auto_generate_from_docs.")

    scoped_ids = [d.id for d in docs]
    metrics = run_rag_evaluation(cases, document_ids=scoped_ids)

    record = EvaluationResult(
        user_id=current_user.id,
        run_name=payload.run_name[:250],
        total_questions=metrics["total_questions"],
        answer_correctness=metrics["answer_correctness"],
        retrieval_relevance=metrics["retrieval_relevance"],
        citation_correctness=metrics["citation_correctness"],
        evidence_coverage=metrics["evidence_coverage"],
        unsupported_answer_rate=metrics["unsupported_answer_rate"],
        avg_latency_ms=metrics["avg_latency_ms"],
        question_results=metrics["question_results"],
        generation_mode=metrics["generation_mode"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return EvaluationResultOut.model_validate(record)


@router.get("/evaluation/results", response_model=List[EvaluationResultOut])
def list_evaluation_results(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(EvaluationResult)
        .filter(EvaluationResult.user_id == current_user.id)
        .order_by(EvaluationResult.created_at.desc())
        .limit(20)
        .all()
    )
    return [EvaluationResultOut.model_validate(r) for r in rows]
