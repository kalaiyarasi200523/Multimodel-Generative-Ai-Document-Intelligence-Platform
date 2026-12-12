from typing import Any, Dict, List

import openpyxl


def _clean_cell(val: Any) -> str:
    if val is None:
        return ""
    return str(val).replace("\n", " ").strip()


def process_xlsx(file_path: str) -> Dict[str, Any]:
    """Read worksheets, rows, columns, and structured tables from an XLSX workbook."""
    wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
    pages_data: List[Dict[str, Any]] = []
    total_tables = 0

    try:
        props = wb.properties
        raw_meta = {
            "title": getattr(props, "title", "") or "",
            "author": getattr(props, "creator", "") or "",
            "subject": getattr(props, "subject", "") or "",
            "created": props.created.isoformat() if getattr(props, "created", None) else "",
        }

        for sheet_idx, sheet_name in enumerate(wb.sheetnames, start=1):
            ws = wb[sheet_name]
            rows: List[List[str]] = []
            for row in ws.iter_rows(values_only=True):
                cleaned = [_clean_cell(c) for c in row]
                if any(cleaned):
                    rows.append(cleaned)

            if not rows:
                pages_data.append(
                    {
                        "page_number": sheet_idx,
                        "section_title": f"Sheet: {sheet_name}",
                        "raw_text": f"Worksheet '{sheet_name}' contains no populated cells.",
                        "ocr_text": "",
                        "combined_text": f"Worksheet '{sheet_name}' contains no populated cells.",
                        "is_scanned": False,
                        "ocr_confidence": None,
                        "tables": [],
                        "word_count": 6,
                    }
                )
                continue

            total_tables += 1
            max_cols = max(len(r) for r in rows)
            normalized_rows = [r + [""] * (max_cols - len(r)) for r in rows]
            headers = normalized_rows[0]

            lines = [f"Worksheet: {sheet_name}", f"Columns: {' | '.join(h for h in headers if h)}"]
            for r_idx, r in enumerate(normalized_rows[1:], start=2):
                paired = [
                    f"{headers[c_i] if headers[c_i] else f'Col{c_i+1}'}: {r[c_i]}"
                    for c_i in range(max_cols)
                    if r[c_i]
                ]
                if paired:
                    lines.append(f"Row {r_idx}: " + "; ".join(paired))

            combined_text = "\n".join(lines)
            table_obj = {
                "table_index": 1,
                "sheet_name": sheet_name,
                "page_number": sheet_idx,
                "rows": normalized_rows[:250],
                "row_count": len(normalized_rows),
                "col_count": max_cols,
            }

            pages_data.append(
                {
                    "page_number": sheet_idx,
                    "section_title": f"Sheet: {sheet_name}",
                    "raw_text": combined_text,
                    "ocr_text": "",
                    "combined_text": combined_text,
                    "is_scanned": False,
                    "ocr_confidence": None,
                    "tables": [table_obj],
                    "word_count": len(combined_text.split()),
                }
            )
    finally:
        wb.close()

    return {
        "page_count": len(pages_data),
        "ocr_used": False,
        "ocr_pages_count": 0,
        "tables_count": total_tables,
        "raw_file_metadata": raw_meta,
        "pages": pages_data,
    }
