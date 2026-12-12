from typing import Any, Dict, List

from docx import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph


def _iter_block_items(parent):
    """Yield paragraphs and tables in exact document body order."""
    parent_elm = parent.element.body
    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


def process_docx(file_path: str) -> Dict[str, Any]:
    """Extract headings, paragraphs, tables, and structure from a DOCX file."""
    doc = DocxDocument(file_path)
    props = doc.core_properties

    sections: List[Dict[str, Any]] = []
    current_heading = "Document Overview"
    current_lines: List[str] = []
    current_tables: List[Dict[str, Any]] = []
    headings_found: List[str] = []
    total_tables = 0

    def flush_page():
        nonlocal current_lines, current_tables
        text = "\n".join(current_lines).strip()
        if text or current_tables:
            page_num = len(sections) + 1
            sections.append(
                {
                    "page_number": page_num,
                    "section_title": current_heading,
                    "raw_text": text,
                    "ocr_text": "",
                    "combined_text": text,
                    "is_scanned": False,
                    "ocr_confidence": None,
                    "tables": current_tables,
                    "word_count": len(text.split()),
                }
            )
            current_lines = []
            current_tables = []

    for block in _iter_block_items(doc):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if not text:
                continue
            style_name = (block.style.name or "") if block.style else ""
            is_heading = style_name.lower().startswith("heading") or style_name.lower() in {"title", "subtitle"}
            if is_heading:
                headings_found.append(text)
                if sum(len(l.split()) for l in current_lines) > 180 or current_tables:
                    flush_page()
                current_heading = text[:120]
                current_lines.append(f"## {text}")
            else:
                current_lines.append(text)
                if sum(len(l.split()) for l in current_lines) >= 480:
                    flush_page()
        elif isinstance(block, Table):
            total_tables += 1
            rows = []
            for row in block.rows:
                cells = [cell.text.replace("\n", " ").strip() for cell in row.cells]
                rows.append(cells)
            table_obj = {
                "table_index": total_tables,
                "page_number": len(sections) + 1,
                "rows": rows,
                "row_count": len(rows),
                "col_count": max((len(r) for r in rows), default=0),
            }
            current_tables.append(table_obj)
            table_lines = [f"[Table {total_tables}]"]
            for r in rows:
                if any(r):
                    table_lines.append(" | ".join(r))
            current_lines.append("\n".join(table_lines))

    flush_page()

    if not sections:
        sections.append(
            {
                "page_number": 1,
                "section_title": "Empty Document",
                "raw_text": "",
                "ocr_text": "",
                "combined_text": "",
                "is_scanned": False,
                "ocr_confidence": None,
                "tables": [],
                "word_count": 0,
            }
        )

    created_str = props.created.isoformat() if getattr(props, "created", None) else ""
    return {
        "page_count": len(sections),
        "ocr_used": False,
        "ocr_pages_count": 0,
        "tables_count": total_tables,
        "headings": headings_found,
        "raw_file_metadata": {
            "title": props.title or "",
            "author": props.author or "",
            "subject": props.subject or "",
            "created": created_str,
        },
        "pages": sections,
    }
