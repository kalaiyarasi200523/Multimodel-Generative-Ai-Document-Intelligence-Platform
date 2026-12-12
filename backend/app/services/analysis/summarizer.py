import re
from collections import Counter
from typing import Any, Dict, List

from app.services.rag.llm_client import generate_grounded_completion


def summarize_document_pages(
    document_id: int,
    document_name: str,
    pages: List[Dict[str, Any]],
    max_sentences: int = 6,
) -> Dict[str, Any]:
    """Produce a source-grounded summary with page-level citations."""
    all_sentences: List[Dict[str, Any]] = []
    word_freq: Counter = Counter()

    for p in pages:
        pnum = p.get("page_number", 1)
        sec = p.get("section_title", f"Page {pnum}")
        text = (p.get("combined_text") or "").strip()
        if not text:
            continue
        tokens = re.findall(r"[a-z]{3,}", text.lower())
        word_freq.update(tokens)
        for idx, sent in enumerate(re.split(r"(?<=[.!?])\s+|\n+", text)):
            cleaned = sent.strip().lstrip("#").strip()
            if len(cleaned) < 25 or cleaned.startswith("[Table"):
                continue
            all_sentences.append(
                {
                    "text": cleaned,
                    "page_number": pnum,
                    "section_title": sec,
                    "order": (pnum * 1000) + idx,
                }
            )

    if not all_sentences:
        return {
            "document_id": document_id,
            "document_name": document_name,
            "summary": "No extractable text was found in this document to summarize.",
            "key_points": [],
            "generation_mode": "local_grounded_fallback",
            "citations": [],
        }

    # Try LLM grounded summarization if configured
    excerpt_budget = "\n\n".join(
        f"[Page {p.get('page_number', 1)} - {p.get('section_title', '')}]\n{(p.get('combined_text') or '')[:1800]}"
        for p in pages[:8]
        if (p.get("combined_text") or "").strip()
    )
    sys_prompt = (
        "Summarize the document strictly from the provided pages. "
        "Include key facts, figures, parties, and obligations if present, with (Page X) references. Never invent details."
    )
    llm_text, mode = generate_grounded_completion(sys_prompt, f"Document: {document_name}\n\n{excerpt_budget}", temperature=0.1)

    # Score sentences for extractive key points & fallback summary
    scored = []
    for item in all_sentences:
        words = re.findall(r"[a-z]{3,}", item["text"].lower())
        tf_score = sum(word_freq[w] for w in words) / max(len(words), 1)
        has_num = 1.4 if re.search(r"[$€£₹\d%]", item["text"]) else 1.0
        pos_bonus = 1.25 if item["page_number"] <= 2 else 1.0
        scored.append((tf_score * has_num * pos_bonus, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [s[1] for s in scored[:max_sentences]]
    selected.sort(key=lambda x: x["order"])

    key_points = [f"{s['text']} (Page {s['page_number']})" for s in selected]
    citations = [
        {
            "document_id": document_id,
            "document_name": document_name,
            "page_number": s["page_number"],
            "section_title": s["section_title"],
            "chunk_id": f"doc_{document_id}_p_{s['page_number']}",
            "excerpt": s["text"][:280],
            "score": 1.0,
            "chunk_type": "text",
        }
        for s in selected
    ]

    summary_text = llm_text if llm_text else " ".join(s["text"] for s in selected)
    return {
        "document_id": document_id,
        "document_name": document_name,
        "summary": summary_text,
        "key_points": key_points,
        "generation_mode": mode,
        "citations": citations,
    }
