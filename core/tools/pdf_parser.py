import logging
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:
    import fitz

logger = logging.getLogger(__name__)

DEFAULT_CHUNK_SIZE = 2000
DEFAULT_OVERLAP = 200
OCR_THRESHOLD = 50


def extract_text(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    pages = []
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text()
        if text.strip():
            pages.append(f"\n[Страница {page_num}]\n{text}")
    doc.close()
    return "".join(pages)


def extract_text_with_ocr_fallback(pdf_path: str) -> tuple:
    text = extract_text(pdf_path)
    avg_per_page = len(text) / max(1, text.count("[Страница "))

    if len(text) > 200 and avg_per_page >= OCR_THRESHOLD:
        return text, "text_layer"

    logger.info(f"Текстовый слой пустой/скудный ({len(text)} симв.), запускаю OCR")
    try:
        from core.tools.ocr import ocr_pdf
        ocr_text = ocr_pdf(pdf_path)
        if ocr_text.strip():
            return ocr_text, "ocr"
        return text, "empty"
    except Exception as e:
        logger.error(f"OCR не удался: {e}")
        return text, "text_layer_only"


def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE,
               overlap: int = DEFAULT_OVERLAP) -> list:
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = end - overlap
    return chunks


def parse_pdf(pdf_path: str) -> dict:
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF не найден: {pdf_path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Не PDF-файл: {pdf_path}")

    text, source = extract_text_with_ocr_fallback(str(path))
    if not text.strip():
        raise ValueError(f"PDF без извлекаемого текста (и OCR не помог): {pdf_path}")

    chunks = chunk_text(text)
    return {
        "title": path.stem,
        "path": str(path.resolve()),
        "text": text,
        "chunks": chunks,
        "char_count": len(text),
        "chunk_count": len(chunks),
        "extraction_method": source,
    }
