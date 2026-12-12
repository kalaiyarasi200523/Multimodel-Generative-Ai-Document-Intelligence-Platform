import re
from typing import Any, Dict, List


def _split_paragraphs(text: str) -> List[str]:
    blocks = re.split(r"\n\s*\n", text.strip())
    return [b.strip() for b in blocks if b.strip()]


def build_semantic_chunks(
    document_id: int,
    document_name: str,
    pages: List[Dict[str, Any]],
    chunk_size: int = 750,
    chunk_overlap: int = 120,
) -> List[Dict[str, Any]]:
    """Split extracted pages into semantic, context-preserving chunks with source metadata."""
    chunks: List[Dict[str, Any]] = []
    chunk_counter = 0

    for page in pages:
        page_num = page.get("page_number", 1)
        default_section = page.get("section_title") or f"Page {page_num}"
        is_scanned = bool(page.get("is_scanned", False))
        combined_text = (page.get("combined_text") or "").strip()
        tables = page.get("tables") or []

        # Create dedicated structured chunks for tables first
        for t in tables:
            rows = t.get("rows") or []
            if not rows:
                continue
            table_lines = [f"Table {t.get('table_index', 1)} ({default_section}):"]
            for row in rows[:60]:
                cells = [str(c).strip() for c in row]
                if any(cells):
                    table_lines.append(" | ".join(cells))
            table_text = "\n".join(table_lines).strip()
            if len(table_text) > 15:
                chunk_counter += 1
                chunks.append(
                    {
                        "chunk_uid": f"doc_{document_id}_c_{chunk_counter}",
                        "document_id": document_id,
                        "document_name": document_name,
                        "page_number": page_num,
                        "section_title": default_section,
                        "chunk_index": chunk_counter,
                        "chunk_type": "table",
                        "content": table_text,
                        "token_count": len(table_text.split()),
                    }
                )

        if not combined_text:
            continue

        paragraphs = _split_paragraphs(combined_text)
        active_section = default_section
        buffer = ""

        def emit_chunk(text_val: str, sec: str):
            nonlocal chunk_counter
            cleaned = text_val.strip()
            if len(cleaned) < 12:
                return
            chunk_counter += 1
            chunks.append(
                {
                    "chunk_uid": f"doc_{document_id}_c_{chunk_counter}",
                    "document_id": document_id,
                    "document_name": document_name,
                    "page_number": page_num,
                    "section_title": sec,
                    "chunk_index": chunk_counter,
                    "chunk_type": "ocr" if is_scanned else "text",
                    "content": cleaned,
                    "token_count": len(cleaned.split()),
                }
            )

        for para in paragraphs:
            # Update active section if paragraph starts with a heading
            first_line = para.splitlines()[0].lstrip("#").strip()
            if (
                len(first_line) <= 100
                and (
                    para.lstrip().startswith("#")
                    or re.match(r"^(?:Article|Section|Clause|\d+(?:\.\d+)*\.?)\s+[A-Z]", first_line)
                    or first_line.isupper()
                )
            ):
                if buffer:
                    emit_chunk(buffer, active_section)
                    buffer = ""
                active_section = first_line[:110]

            if len(buffer) + len(para) + 2 <= chunk_size:
                buffer = f"{buffer}\n\n{para}".strip() if buffer else para
            else:
                if buffer:
                    emit_chunk(buffer, active_section)
                    overlap_tail = buffer[-chunk_overlap:].strip() if chunk_overlap > 0 else ""
                    buffer = f"{overlap_tail}\n{para}".strip() if overlap_tail else para
                else:
                    # Single very long paragraph: split by sentences
                    sentences = re.split(r"(?<=[.!?])\s+", para)
                    temp = ""
                    for sent in sentences:
                        if len(temp) + len(sent) + 1 <= chunk_size:
                            temp = f"{temp} {sent}".strip() if temp else sent
                        else:
                            if temp:
                                emit_chunk(temp, active_section)
                            temp = sent
                    buffer = temp

        if buffer:
            emit_chunk(buffer, active_section)

    return chunks
