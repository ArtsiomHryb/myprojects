import logging
from pathlib import Path
import fitz

logger = logging.getLogger(__name__)

DEFAULT_CHUNK_SIZE = 2000
DEFAULT_OVERLAP = 200


def extract_text(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    pages = []
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text()
        if text.strip():
            pages.append(f"\n[Страница {page_num}]\n{text}")
    doc.close()
    return "".join(pages)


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

    text = extract_text(str(path))
    if not text.strip():
        raise ValueError(f"PDF без извлекаемого текста (возможно, скан): {pdf_path}")

    chunks = chunk_text(text)
    return {
        "title": path.stem,
        "path": str(path.resolve()),
        "text": text,
        "chunks": chunks,
        "char_count": len(text),
        "chunk_count": len(chunks),
    }
