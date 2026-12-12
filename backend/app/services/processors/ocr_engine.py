import io
import shutil
from typing import Any, Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

_RAPID_OCR = None
_RAPID_OCR_ERROR: Optional[str] = None


def _get_rapid_ocr():
    global _RAPID_OCR, _RAPID_OCR_ERROR
    if _RAPID_OCR is not None or _RAPID_OCR_ERROR is not None:
        return _RAPID_OCR
    try:
        from rapidocr_onnxruntime import RapidOCR

        _RAPID_OCR = RapidOCR()
    except Exception as exc:
        _RAPID_OCR_ERROR = str(exc)
        _RAPID_OCR = None
    return _RAPID_OCR


def get_ocr_backend_name() -> str:
    if _get_rapid_ocr() is not None:
        return "RapidOCR (ONNX Runtime)"
    if shutil.which("tesseract"):
        return "Tesseract OCR"
    return "Unavailable (No OCR Engine)"


def preprocess_image_for_ocr(image: Image.Image) -> Image.Image:
    """Enhance scanned or low-contrast images before running OCR."""
    img = ImageOps.exif_transpose(image)
    if img.mode != "RGB":
        img = img.convert("RGB")
    # Upscale small images so small fonts remain legible
    w, h = img.size
    if max(w, h) < 1200:
        scale = min(2.5, 1400.0 / max(w, h, 1))
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(1.35)
    gray = gray.filter(ImageFilter.SHARPEN)
    return gray.convert("RGB")


def run_ocr_on_pil(image: Image.Image) -> Dict[str, Any]:
    """Run OCR on a PIL Image, returning extracted text, average confidence, and backend."""
    prepared = preprocess_image_for_ocr(image)

    rapid = _get_rapid_ocr()
    if rapid is not None:
        try:
            arr = np.array(prepared)
            result, _ = rapid(arr)
            if not result:
                return {"text": "", "confidence": 0.0, "backend": "RapidOCR (ONNX Runtime)"}
            lines = []
            scores = []
            for item in result:
                if len(item) >= 3:
                    text_val = str(item[1]).strip()
                    conf_val = float(item[2]) if item[2] is not None else 0.0
                    if text_val:
                        lines.append(text_val)
                        scores.append(conf_val)
            avg_conf = round(sum(scores) / len(scores), 4) if scores else 0.0
            return {
                "text": "\n".join(lines),
                "confidence": avg_conf,
                "backend": "RapidOCR (ONNX Runtime)",
            }
        except Exception as exc:
            return {"text": "", "confidence": 0.0, "backend": f"RapidOCR Error: {exc}"}

    # Fallback to pytesseract if tesseract binary is present
    if shutil.which("tesseract"):
        try:
            import pytesseract

            text = pytesseract.image_to_string(prepared)
            return {"text": text.strip(), "confidence": 0.75 if text.strip() else 0.0, "backend": "Tesseract OCR"}
        except Exception as exc:
            return {"text": "", "confidence": 0.0, "backend": f"Tesseract Error: {exc}"}

    return {"text": "", "confidence": 0.0, "backend": "Unavailable"}


def run_ocr_on_bytes(image_bytes: bytes) -> Dict[str, Any]:
    with Image.open(io.BytesIO(image_bytes)) as img:
        return run_ocr_on_pil(img)
