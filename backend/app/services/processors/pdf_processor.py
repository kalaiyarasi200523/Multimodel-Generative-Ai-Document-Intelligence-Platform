import io
import re
from typing import Any, Dict, List

import pymupdf as fitz  # PyMuPDF
from PIL import Image

from app.services.processors.ocr_engine import run_ocr_on_pil


def _infer_section_title(text: str, page_number: int) -> str:
    for line in text.splitlines():
        cleaned = line.strip()
        if 4 <= len(cleaned) <= 100 and (
            cleaned.isupper()
            or re.match(r"^(\d+(\.\d+)*\.?|Section\s+\d+|Article\s+[IVX\d]+|Clause\s+\d+)", cleaned, re.IGNORECASE)
        ):
            return cleaned
    for line in text.splitlines():
        cleaned = line.strip()
        if 4 <= len(cleaned) <= 85:
            return cleaned
    return f"Page {page_number}"


def _format_table_as_text(rows: List[List[str]], table_idx: int) -> str:
    if not rows:
        return ""
    lines = [f"[Table {table_idx}]"]
    for row in rows:
        cells = [str(c).replace("\n", " ").strip() if c is not None else "" for c in row]
        if any(cells):
            lines.append(" | ".join(cells))
    return "\n".join(lines)


def process_pdf(file_path: str) -> Dict[str, Any]:
    """Extract text, tables, metadata, and OCR for scanned pages from a PDF."""
    doc = fitz.open(file_path)
    raw_meta = doc.metadata or {}
    pages_data: List[Dict[str, Any]] = []
    ocr_pages_count = 0
    total_tables_count = 0

    try:
        for idx, page in enumerate(doc):
            page_number = idx + 1
            raw_text = (page.get_text("text") or "").strip()

            # Extract tables using PyMuPDF table finder
            page_tables: List[Dict[str, Any]] = []
            table_texts: List[str] = []
            try:
                tf = page.find_tables()
                for t_idx, table in enumerate(tf.tables, start=1):
                    extracted = table.extract()
                    if extracted and len(extracted) >= 1:
                        cleaned_rows = [
                            [str(cell).strip() if cell is not None else "" for cell in row]
                            for row in extracted
                        ]
                        page_tables.append(
                            {
                                "table_index": t_idx,
                                "page_number": page_number,
                                "rows": cleaned_rows,
                                "row_count": len(cleaned_rows),
                                "col_count": max((len(r) for r in cleaned_rows), default=0),
                            }
                        )
                        table_texts.append(_format_table_as_text(cleaned_rows, t_idx))
            except Exception:
                pass

            total_tables_count += len(page_tables)

            # Detect scanned page: very little native text and contains images (or empty text)
            images = page.get_images(full=True)
            is_scanned = len(raw_text) < 40 and (len(images) > 0 or len(raw_text) == 0)
            ocr_text = ""
            ocr_confidence = None

            if is_scanned:
                pix = page.get_pixmap(dpi=220, alpha=False)
                pil_img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_res = run_ocr_on_pil(pil_img)
                ocr_text = ocr_res.get("text", "").strip()
                ocr_confidence = ocr_res.get("confidence", 0.0)
                if ocr_text:
                    ocr_pages_count += 1

            base_text = raw_text if raw_text else ocr_text
            if raw_text and ocr_text and ocr_text not in raw_text:
                base_text = f"{raw_text}\n\n{ocr_text}"

            combined_parts = [p for p in [base_text, *table_texts] if p]
            combined_text = "\n\n".join(combined_parts).strip()
            section_title = _infer_section_title(combined_text, page_number)

            pages_data.append(
                {
                    "page_number": page_number,
                    "section_title": section_title,
                    "raw_text": raw_text,
                    "ocr_text": ocr_text,
                    "combined_text": combined_text,
                    "is_scanned": is_scanned,
                    "ocr_confidence": ocr_confidence,
                    "tables": page_tables,
                    "word_count": len(combined_text.split()),
                }
            )
    finally:
        page_count = len(doc)
        doc.close()

    return {
        "page_count": page_count,
        "ocr_used": ocr_pages_count > 0,
        "ocr_pages_count": ocr_pages_count,
        "tables_count": total_tables_count,
        "raw_file_metadata": {
            "title": raw_meta.get("title") or "",
            "author": raw_meta.get("author") or "",
            "subject": raw_meta.get("subject") or "",
            "creator": raw_meta.get("creator") or "",
            "creationDate": raw_meta.get("creationDate") or "",
        },
        "pages": pages_data,
    }
