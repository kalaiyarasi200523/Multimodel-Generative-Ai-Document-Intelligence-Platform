from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.models import ChatMessage, ChatSession, Document, User
from app.schemas.schemas import ChatAskRequest, ChatMessageOut, ChatSessionOut
from app.services.rag.rag_pipeline import answer_question

router = APIRouter(prefix="/api/chat", tags=["RAG Chat"])


@router.get("/sessions", response_model=List[ChatSessionOut])
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(ChatSession)
        .options(joinedload(ChatSession.messages))
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )
    return [ChatSessionOut.model_validate(s) for s in sessions]


@router.post("/sessions", response_model=ChatSessionOut, status_code=status.HTTP_201_CREATED)
def create_session(
    title: str = "New Document Chat",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = ChatSession(user_id=current_user.id, title=title[:250], document_ids=[])
    db.add(session)
    db.commit()
    db.refresh(session)
    return ChatSessionOut.model_validate(session)


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    db.delete(session)
    db.commit()
    return {"deleted": True, "session_id": session_id}


@router.post("/ask", response_model=dict)
def ask_rag_question(
    payload: ChatAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Ensure scoped document_ids belong to current user
    allowed_doc_ids = [
        d.id
        for d in db.query(Document.id)
        .filter(Document.owner_id == current_user.id, Document.processing_status == "completed")
        .all()
    ]
    if payload.document_ids:
        scoped_ids = [did for did in payload.document_ids if did in allowed_doc_ids]
        if not scoped_ids:
            raise HTTPException(status_code=400, detail="None of the selected documents are processed and accessible.")
    else:
        scoped_ids = allowed_doc_ids

    session: ChatSession
    if payload.session_id:
        session = (
            db.query(ChatSession)
            .options(joinedload(ChatSession.messages))
            .filter(ChatSession.id == payload.session_id, ChatSession.user_id == current_user.id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found.")
    else:
        title = payload.question.strip()[:60]
        session = ChatSession(user_id=current_user.id, title=title, document_ids=scoped_ids)
        db.add(session)
        db.commit()
        db.refresh(session)

    history = [{"role": m.role, "content": m.content} for m in (session.messages or [])[-8:]]

    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=payload.question.strip(),
        citations=[],
        evidence_sufficient=True,
        generation_mode="user",
        confidence_score=1.0,
        latency_ms=0,
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    if not scoped_ids:
        rag_result = {
            "answer": "The uploaded documents do not contain sufficient information to establish this answer.",
            "citations": [],
            "evidence_sufficient": False,
            "generation_mode": "local_grounded_fallback",
            "confidence_score": 0.0,
            "latency_ms": 0,
        }
    else:
        rag_result = answer_question(
            question=payload.question.strip(),
            document_ids=scoped_ids,
            top_k=payload.top_k,
            history=history,
        )

    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=rag_result["answer"],
        citations=rag_result["citations"],
        evidence_sufficient=rag_result["evidence_sufficient"],
        generation_mode=rag_result["generation_mode"],
        confidence_score=rag_result["confidence_score"],
        latency_ms=rag_result["latency_ms"],
    )
    session.document_ids = scoped_ids
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "session_id": session.id,
        "user_message": ChatMessageOut.model_validate(user_msg),
        "assistant_message": ChatMessageOut.model_validate(assistant_msg),
    }
