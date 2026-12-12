from typing import Any, Dict, List

from PIL import Image, ImageSequence

from app.services.processors.ocr_engine import run_ocr_on_pil


def process_image(file_path: str) -> Dict[str, Any]:
    """Process PNG, JPG, JPEG, or multi-page TIFF images via OCR."""
    pages_data: List[Dict[str, Any]] = []
    ocr_pages_count = 0
    raw_meta: Dict[str, Any] = {}

    with Image.open(file_path) as img:
        raw_meta = {
            "format": img.format or "",
            "size": f"{img.width}x{img.height}",
            "mode": img.mode,
        }
        for idx, frame in enumerate(ImageSequence.Iterator(img), start=1):
            ocr_res = run_ocr_on_pil(frame.copy())
            ocr_text = ocr_res.get("text", "").strip()
            confidence = ocr_res.get("confidence", 0.0)
            if ocr_text:
                ocr_pages_count += 1
            pages_data.append(
                {
                    "page_number": idx,
                    "section_title": f"Scanned Image Page {idx}",
                    "raw_text": "",
                    "ocr_text": ocr_text,
                    "combined_text": ocr_text,
                    "is_scanned": True,
                    "ocr_confidence": confidence,
                    "tables": [],
                    "word_count": len(ocr_text.split()),
                }
            )

    return {
        "page_count": len(pages_data),
        "ocr_used": True,
        "ocr_pages_count": ocr_pages_count,
        "tables_count": 0,
        "raw_file_metadata": raw_meta,
        "pages": pages_data,
    }
