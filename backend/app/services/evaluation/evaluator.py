import re
from typing import Any, Dict, List, Optional

from app.models.models import Document, DocumentPage
from app.services.rag.rag_pipeline import INSUFFICIENT_EVIDENCE_MESSAGE, answer_question


def generate_grounded_test_cases_from_docs(docs: List[Document], pages_by_doc: Dict[int, List[DocumentPage]]) -> List[Dict[str, Any]]:
    """Build deterministic evaluation questions directly from real indexed document sentences plus an unanswerable probe."""
    cases: List[Dict[str, Any]] = []
    for doc in docs[:4]:
        pages = pages_by_doc.get(doc.id, [])
        for p in pages:
            text = (p.combined_text or "").strip()
            if not text:
                continue
            # Pick a fact-rich sentence containing numbers, dates, or named terms
            candidates = [
                s.strip()
                for s in re.split(r"(?<=[.!?])\s+|\n+", text)
                if 35 <= len(s.strip()) <= 220 and re.search(r"[$€£₹\d%]|[A-Z][a-z]+\s+[A-Z][a-z]+", s)
            ]
            if not candidates:
                candidates = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 35 <= len(s.strip()) <= 200]
            if candidates:
                sent = candidates[0]
                keywords = [
                    w.strip(".,;:()")
                    for w in re.findall(r"[$€£₹]?\d[\d,\.]*%?|[A-Za-z]{5,}", sent)
                    if w.lower() not in {"there", "which", "where", "shall", "under", "between", "within", "these", "those", "about"}
                ][:4]
                if keywords:
                    cases.append(
                        {
                            "question": f"According to {doc.original_filename}, what is stated regarding {' and '.join(keywords[:2])}?",
                            "expected_keywords": keywords,
                            "expected_document_id": doc.id,
                            "expected_page_number": p.page_number,
                            "should_be_unanswerable": False,
                        }
                    )
                    break

    # Add an unanswerable hallucination-control probe
    cases.append(
        {
            "question": "What is the secret quantum encryption passphrase for Mars orbital docking station Z-99?",
            "expected_keywords": [],
            "expected_document_id": None,
            "expected_page_number": None,
            "should_be_unanswerable": True,
        }
    )
    return cases


def run_rag_evaluation(
    test_cases: List[Dict[str, Any]],
    document_ids: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Execute actual RAG pipeline against test cases and compute measured evaluation metrics."""
    if not test_cases:
        return {
            "total_questions": 0,
            "answer_correctness": 0.0,
            "retrieval_relevance": 0.0,
            "citation_correctness": 0.0,
            "evidence_coverage": 0.0,
            "unsupported_answer_rate": 0.0,
            "avg_latency_ms": 0.0,
            "question_results": [],
            "generation_mode": "local_grounded_fallback",
        }

    results: List[Dict[str, Any]] = []
    correct_sum = 0.0
    retrieval_sum = 0.0
    citation_sum = 0.0
    coverage_sum = 0.0
    unsupported_count = 0
    latencies: List[int] = []
    mode_used = "local_grounded_fallback"

    for tc in test_cases:
        q = tc["question"]
        expected_kw = [k.lower() for k in (tc.get("expected_keywords") or [])]
        exp_doc_id = tc.get("expected_document_id")
        exp_page = tc.get("expected_page_number")
        should_refuse = bool(tc.get("should_be_unanswerable", False))

        rag_out = answer_question(q, document_ids=document_ids, top_k=5)
        mode_used = rag_out["generation_mode"]
        ans = rag_out["answer"]
        cits = rag_out["citations"]
        ev_suff = bool(rag_out["evidence_sufficient"])
        latencies.append(int(rag_out["latency_ms"]))

        refused = (not ev_suff) or (INSUFFICIENT_EVIDENCE_MESSAGE.lower() in ans.lower())

        if should_refuse:
            answer_ok = 1.0 if refused else 0.0
            retrieval_ok = 1.0 if refused else 0.0
            citation_ok = 1.0 if refused else 0.0
            evidence_ok = 1.0 if refused else 0.0
            is_unsupported = not refused
        else:
            ans_lower = ans.lower()
            kw_hits = sum(1 for k in expected_kw if k in ans_lower) if expected_kw else (1 if not refused else 0)
            answer_ok = round(kw_hits / max(len(expected_kw), 1), 3) if not refused else 0.0

            doc_hit = any(c["document_id"] == exp_doc_id for c in cits) if exp_doc_id else bool(cits)
            page_hit = any(
                (c["document_id"] == exp_doc_id if exp_doc_id else True) and c["page_number"] == exp_page
                for c in cits
            ) if exp_page else bool(cits)

            retrieval_ok = 1.0 if doc_hit else 0.0
            citation_ok = 1.0 if (doc_hit and page_hit) else (0.5 if doc_hit else 0.0)
            evidence_ok = 1.0 if (ev_suff and len(cits) > 0) else 0.0
            is_unsupported = (not refused) and len(cits) == 0

        if is_unsupported:
            unsupported_count += 1

        correct_sum += answer_ok
        retrieval_sum += retrieval_ok
        citation_sum += citation_ok
        coverage_sum += evidence_ok

        results.append(
            {
                "question": q,
                "should_be_unanswerable": should_refuse,
                "answer_preview": ans[:260],
                "evidence_sufficient": ev_suff,
                "citations_count": len(cits),
                "answer_correctness": answer_ok,
                "retrieval_relevance": retrieval_ok,
                "citation_correctness": citation_ok,
                "evidence_coverage": evidence_ok,
                "unsupported_hallucination": is_unsupported,
                "latency_ms": rag_out["latency_ms"],
            }
        )

    n = len(test_cases)
    return {
        "total_questions": n,
        "answer_correctness": round((correct_sum / n) * 100, 1),
        "retrieval_relevance": round((retrieval_sum / n) * 100, 1),
        "citation_correctness": round((citation_sum / n) * 100, 1),
        "evidence_coverage": round((coverage_sum / n) * 100, 1),
        "unsupported_answer_rate": round((unsupported_count / n) * 100, 1),
        "avg_latency_ms": round(sum(latencies) / n, 1),
        "question_results": results,
        "generation_mode": mode_used,
    }
