from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.models import (
    ContractAnalysisReport,
    Document,
    DocumentComparison,
    User,
)
from app.schemas.schemas import (
    CompareDocumentsRequest,
    ContractAnalysisOut,
    ContractThreeVersionRequest,
    DocumentComparisonOut,
    DocumentMetadataOut,
    ExtractionResponse,
    SummarizeRequest,
    SummarizeResponse,
)
from app.services.analysis.classifier_metadata import classify_document
from app.services.analysis.comparison_engine import compare_multiple_documents
from app.services.analysis.contract_intelligence import analyze_three_contract_versions
from app.services.analysis.summarizer import summarize_document_pages

router = APIRouter(prefix="/api/analysis", tags=["Analysis & Comparison"])


def _load_user_doc_payload(db: Session, user_id: int, doc_id: int) -> Dict[str, Any]:
    doc = (
        db.query(Document)
        .options(joinedload(Document.pages), joinedload(Document.metadata_record))
        .filter(Document.id == doc_id, Document.owner_id == user_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found.")
    if doc.processing_status != "completed":
        raise HTTPException(status_code=400, detail=f"Document '{doc.original_filename}' is not completed yet (status: {doc.processing_status}).")
    pages = [
        {
            "page_number": p.page_number,
            "section_title": p.section_title,
            "combined_text": p.combined_text,
            "tables": p.tables_json or [],
            "is_scanned": p.is_scanned,
        }
        for p in doc.pages
    ]
    return {
        "id": doc.id,
        "name": doc.original_filename,
        "file_type": doc.file_type,
        "category": doc.category,
        "pages": pages,
        "doc_obj": doc,
    }


@router.post("/{doc_id}/summarize", response_model=SummarizeResponse)
def summarize_document(
    doc_id: int,
    payload: SummarizeRequest = SummarizeRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc_data = _load_user_doc_payload(db, current_user.id, doc_id)
    res = summarize_document_pages(doc_id, doc_data["name"], doc_data["pages"], max_sentences=payload.max_sentences)
    doc = doc_data["doc_obj"]
    doc.summary = res["summary"]
    doc.summary_mode = res["generation_mode"]
    db.commit()
    return SummarizeResponse(**res)


@router.get("/{doc_id}/extract", response_model=ExtractionResponse)
def extract_document_info(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(Document)
        .options(joinedload(Document.metadata_record))
        .filter(Document.id == doc_id, Document.owner_id == current_user.id)
        .first()
    )
    if not doc or not doc.metadata_record:
        raise HTTPException(status_code=404, detail="Extracted metadata not found for this document.")
    return ExtractionResponse(
        document_id=doc.id,
        document_name=doc.original_filename,
        category=doc.category,
        classification_confidence=doc.classification_confidence,
        metadata=DocumentMetadataOut.model_validate(doc.metadata_record),
        tables_count=doc.tables_count,
        ocr_pages_count=doc.ocr_pages_count,
    )


@router.post("/{doc_id}/classify")
def reclassify_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc_data = _load_user_doc_payload(db, current_user.id, doc_id)
    full_text = "\n\n".join(p["combined_text"] for p in doc_data["pages"])
    cat, conf = classify_document(full_text, doc_data["name"])
    doc = doc_data["doc_obj"]
    doc.category = cat
    doc.classification_confidence = conf
    if doc.metadata_record:
        doc.metadata_record.document_type = cat
    db.commit()
    return {"document_id": doc_id, "category": cat, "confidence": conf}


@router.post("/compare", response_model=DocumentComparisonOut)
def compare_documents(
    payload: CompareDocumentsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs_payload = [_load_user_doc_payload(db, current_user.id, did) for did in payload.document_ids]
    result = compare_multiple_documents(docs_payload)
    title = payload.title or f"Comparison: {' vs '.join(d['name'] for d in docs_payload)}"

    record = DocumentComparison(
        user_id=current_user.id,
        title=title[:250],
        document_ids=payload.document_ids,
        summary=result["summary"],
        diff_details=result["diff_details"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return DocumentComparisonOut.model_validate(record)


@router.get("/compare/history", response_model=List[DocumentComparisonOut])
def list_comparisons(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(DocumentComparison)
        .filter(DocumentComparison.user_id == current_user.id)
        .order_by(DocumentComparison.created_at.desc())
        .limit(20)
        .all()
    )
    return [DocumentComparisonOut.model_validate(r) for r in rows]


@router.post("/contracts/analyze-three-versions", response_model=ContractAnalysisOut)
def analyze_three_versions(
    payload: ContractThreeVersionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if len({payload.version1_doc_id, payload.version2_doc_id, payload.version3_doc_id}) < 2:
        raise HTTPException(status_code=400, detail="Please select three distinct document versions for analysis.")

    v1 = _load_user_doc_payload(db, current_user.id, payload.version1_doc_id)
    v2 = _load_user_doc_payload(db, current_user.id, payload.version2_doc_id)
    v3 = _load_user_doc_payload(db, current_user.id, payload.version3_doc_id)

    analysis = analyze_three_contract_versions(v1, v2, v3)
    report = ContractAnalysisReport(
        user_id=current_user.id,
        title=(payload.title or f"3-Version Agreement Analysis: {v1['name']}")[:250],
        version1_doc_id=v1["id"],
        version2_doc_id=v2["id"],
        version3_doc_id=v3["id"],
        comparison_table=analysis["comparison_table"],
        consolidated_report=analysis["consolidated_report"],
        generation_mode=analysis["generation_mode"],
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ContractAnalysisOut.model_validate(report)


@router.get("/contracts/history", response_model=List[ContractAnalysisOut])
def list_contract_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ContractAnalysisReport)
        .filter(ContractAnalysisReport.user_id == current_user.id)
        .order_by(ContractAnalysisReport.created_at.desc())
        .limit(20)
        .all()
    )
    return [ContractAnalysisOut.model_validate(r) for r in rows]


@router.post("/contradictions")
def detect_contradictions_endpoint(
    payload: ContractThreeVersionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    v1 = _load_user_doc_payload(db, current_user.id, payload.version1_doc_id)
    v2 = _load_user_doc_payload(db, current_user.id, payload.version2_doc_id)
    v3 = _load_user_doc_payload(db, current_user.id, payload.version3_doc_id)
    analysis = analyze_three_contract_versions(v1, v2, v3)
    return {
        "contradictions": analysis["consolidated_report"]["contradictions"],
        "missing_information": analysis["consolidated_report"]["missing_information"],
        "risk_observations": analysis["consolidated_report"]["risk_observations"],
        "legal_disclaimer": analysis["consolidated_report"]["legal_disclaimer"],
    }
