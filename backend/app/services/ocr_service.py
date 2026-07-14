"""
OCR service: extracts text from uploaded screenshot/image attachments using
Tesseract (via pytesseract), so error dialogs, blue screens, and application
error messages captured in a screenshot can feed the same AI classification
pipeline as typed descriptions — fulfilling "Upload Screenshot → Read Error
→ Automatically classify issue" from the spec.

Kept as a small, isolated module so a ticket without an image attachment
never pays any OCR cost, and so this can be swapped for a cloud OCR service
later without touching the ticket-creation flow.
"""
import logging
import os

import pytesseract
from PIL import Image

logger = logging.getLogger("resolveai.ocr")

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif", ".tiff"}


def is_image_file(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in IMAGE_EXTENSIONS


def extract_text_from_image(path: str) -> str:
    """
    Returns extracted text, or an empty string if OCR fails/finds nothing —
    callers should treat that as "no additional signal" rather than an error,
    since a blurry or icon-only screenshot legitimately has no text.
    """
    try:
        with Image.open(path) as img:
            text = pytesseract.image_to_string(img)
        return text.strip()
    except pytesseract.TesseractNotFoundError:
        logger.warning("Tesseract binary not found — OCR skipped. Install tesseract-ocr in this environment.")
        return ""
    except Exception:
        logger.exception("OCR extraction failed for %s", path)
        return ""
