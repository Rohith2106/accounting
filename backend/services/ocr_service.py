"""OCR service for extracting text from images and PDFs."""
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
from typing import Optional

from backend.config import TESSERACT_CMD

# Configure Tesseract
if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def extract_text_from_image(image_path: str) -> str:
    """Extract text from image using Tesseract OCR."""
    image = Image.open(image_path)
    text = pytesseract.image_to_string(image)
    return text


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF by converting to images first."""
    images = convert_from_path(pdf_path)
    text_parts = []
    for image in images:
        text = pytesseract.image_to_string(image)
        text_parts.append(text)
    return "\n".join(text_parts)

