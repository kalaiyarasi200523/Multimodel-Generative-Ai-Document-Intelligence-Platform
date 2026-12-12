import re
import time
from typing import Any, Dict, List, Optional

from app.services.rag.llm_client import generate_grounded_completion
from app.services.rag.vector_store import get_vector_store

INSUFFICIENT_EVIDENCE_MESSAGE = "The uploaded documents do not contain sufficient information to establish this answer."

STOP_WORDS = {
    "the", "and", "for", "with", "what", "when", "where", "which", "who", "whom",
    "how", "why", "are", "was", "were", "that", "this", "from", "into", "about",
    "does", "did", "can", "could", "would", "should", "have", "has", "had", "will",
    "between", "under", "within", "there", "their", "they", "document", "documents",
    "agreement", "please", "tell", "give", "show", "list", "explain", "describe",
}


def _extract_query_keywords(question: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9$€£%]{2,}", question.lower())
    return [t for t in tokens if t not in STOP_WORDS]


def _local_extractive_answer(question: str, retrieved: List[Dict[str, Any]]) -> str:
    """Build a strictly grounded answer using verbatim sentences from retrieved chunks."""
    q_terms = _extract_query_keywords(question)
    scored_sentences: List[tuple] = []
    seen = set()

    for hit in retrieved:
        doc_name = hit["document_name"]
        pnum = hit["page_number"]
        content = hit["content"]
        # Split on sentence end or newline for tables/lists
        segments = re.split(r"(?<=[.!?])\s+|\n+", content)
        for seg in segments:
            cleaned = seg.strip()
            if len(cleaned) < 15:
                continue
            key = cleaned.lower()[:120]
            if key in seen:
                continue
            seen.add(key)
            lower_seg = cleaned.lower()
            term_hits = sum(1 for t in q_terms if t in lower_seg)
            if term_hits == 0 and len(scored_sentences) >= 2:
                continue
            score = term_hits * 2.0 + hit["score"]
            scored_sentences.append((score, cleaned, doc_name, pnum, hit["section_title"]))

    scored_sentences.sort(key=lambda x: x[0], reverse=True)
    top_items = scored_sentences[:5]
    if not top_items:
        return INSUFFICIENT_EVIDENCE_MESSAGE

    bullets = []
    for _sc, text_val, doc_name, pnum, sec in top_items:
        bullets.append(f"- {text_val} *(Source: {doc_name}, Page {pnum} — {sec})*")

    return (
        "Based strictly on the retrieved document evidence:\n\n"
        + "\n".join(bullets)
    )


def answer_question(
    question: str,
    document_ids: Optional[List[int]] = None,
    top_k: int = 6,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Retrieve evidence chunks and generate a source-grounded answer with hallucination control."""
    start = time.perf_counter()
    store = get_vector_store()

    # Expand search slightly using recent conversation context if follow-up is short
    effective_query = question.strip()
    if history and len(effective_query.split()) <= 7:
        last_user = next((m["content"] for m in reversed(history) if m.get("role") == "user"), "")
        if last_user and last_user != effective_query:
            effective_query = f"{last_user} {effective_query}"

    hits = store.query(effective_query, top_k=top_k, document_ids=document_ids)
    q_terms = _extract_query_keywords(question)

    if not hits:
        elapsed = int((time.perf_counter() - start) * 1000)
        return {
            "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
            "citations": [],
            "evidence_sufficient": False,
            "generation_mode": "local_grounded_fallback",
            "confidence_score": 0.0,
            "latency_ms": elapsed,
        }

    # Verify strict evidence threshold
    best_hit = hits[0]
    all_hit_text = " ".join(h["content"].lower() for h in hits[:4])
    matched_terms = sum(1 for t in q_terms if t in all_hit_text)
    term_coverage = matched_terms / max(len(q_terms), 1)

    # Reject if semantic+lexical score is weak and keyword coverage is minimal
    if best_hit["score"] < 0.16 or (len(q_terms) >= 2 and term_coverage < 0.34 and best_hit["semantic_score"] < 0.30):
        elapsed = int((time.perf_counter() - start) * 1000)
        return {
            "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
            "citations": [],
            "evidence_sufficient": False,
            "generation_mode": "local_grounded_fallback",
            "confidence_score": round(best_hit["score"], 3),
            "latency_ms": elapsed,
        }

    # Keep only meaningful hits for citations
    relevant_hits = [h for h in hits if h["score"] >= max(0.14, best_hit["score"] * 0.45)][:top_k]

    context_blocks = []
    citations = []
    for idx, h in enumerate(relevant_hits, start=1):
        context_blocks.append(
            f"[Evidence {idx}] Document: {h['document_name']} | Page: {h['page_number']} | Section: {h['section_title']}\n{h['content']}"
        )
        citations.append(
            {
                "document_id": h["document_id"],
                "document_name": h["document_name"],
                "page_number": h["page_number"],
                "section_title": h["section_title"],
                "chunk_id": h["chunk_uid"],
                "excerpt": h["content"][:320] + ("..." if len(h["content"]) > 320 else ""),
                "score": h["score"],
                "chunk_type": h.get("chunk_type", "text"),
            }
        )

    system_prompt = (
        "You are an enterprise document intelligence assistant. Answer ONLY using the provided Evidence blocks. "
        "Cite exact document names and page numbers like (Document, Page X). "
        f"If the evidence is insufficient to answer the question accurately, respond EXACTLY with: {INSUFFICIENT_EVIDENCE_MESSAGE} "
        "Never fabricate figures, dates, clauses, or page numbers."
    )
    user_prompt = f"Question: {question}\n\nEvidence:\n" + "\n\n---\n\n".join(context_blocks)
    llm_answer, mode = generate_grounded_completion(system_prompt, user_prompt, temperature=0.05)

    if llm_answer:
        final_answer = llm_answer
        if INSUFFICIENT_EVIDENCE_MESSAGE.lower() in llm_answer.lower():
            return {
                "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
                "citations": [],
                "evidence_sufficient": False,
                "generation_mode": mode,
                "confidence_score": round(best_hit["score"], 3),
                "latency_ms": int((time.perf_counter() - start) * 1000),
            }
    else:
        final_answer = _local_extractive_answer(question, relevant_hits)
        if final_answer == INSUFFICIENT_EVIDENCE_MESSAGE:
            return {
                "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
                "citations": [],
                "evidence_sufficient": False,
                "generation_mode": "local_grounded_fallback",
                "confidence_score": round(best_hit["score"], 3),
                "latency_ms": int((time.perf_counter() - start) * 1000),
            }

    confidence = round(min(0.98, max(0.35, 0.55 * best_hit["score"] + 0.45 * term_coverage)), 3)
    elapsed = int((time.perf_counter() - start) * 1000)
    return {
        "answer": final_answer,
        "citations": citations,
        "evidence_sufficient": True,
        "generation_mode": mode,
        "confidence_score": confidence,
        "latency_ms": elapsed,
    }
