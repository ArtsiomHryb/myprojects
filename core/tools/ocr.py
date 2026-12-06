import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_LANGS = "rus+eng"


def ocr_image(image_path: str, langs: str = DEFAULT_LANGS) -> str:
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        raise ValueError("Для OCR нужны pytesseract и Pillow")

    img = Image.open(image_path)
    if img.mode != "RGB":
        img = img.convert("RGB")
    text = pytesseract.image_to_string(img, lang=langs)
    return text.strip()


def ocr_pdf(pdf_path: str, langs: str = DEFAULT_LANGS,
            dpi: int = 300, max_pages: int = 200) -> str:
    try:
        from pdf2image import convert_from_path
    except ImportError:
        raise ValueError("Для OCR PDF нужен pdf2image")

    logger.info(f"OCR PDF: {pdf_path} (dpi={dpi}, langs={langs})")
    images = convert_from_path(pdf_path, dpi=dpi, first_page=1, last_page=max_pages)
    parts = []
    for i, img in enumerate(images, start=1):
        text = ocr_image_from_pil(img, langs)
        if text:
            parts.append(f"\n[Страница {i}]\n{text}")
        if i % 10 == 0:
            logger.info(f"OCR: обработано {i}/{len(images)} страниц")
    return "".join(parts)


def ocr_image_from_pil(img, langs: str = DEFAULT_LANGS) -> str:
    import pytesseract
    if img.mode != "RGB":
        img = img.convert("RGB")
    return pytesseract.image_to_string(img, lang=langs).strip()
