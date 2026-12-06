import csv
import json
import logging
from pathlib import Path
from core.tools.pdf_parser import chunk_text, extract_text_with_ocr_fallback
from core.tools.ocr import ocr_image

logger = logging.getLogger(__name__)


def _extract_txt(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def _extract_md(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def _extract_pdf(path):
    text, _ = extract_text_with_ocr_fallback(path)
    return text


def _extract_image(path):
    return ocr_image(path)


def _extract_docx(path):
    try:
        from docx import Document
    except ImportError:
        raise ValueError("Для .docx нужен python-docx: pip install python-docx")
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _extract_html(path):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise ValueError("Для .html нужен beautifulsoup4: pip install beautifulsoup4")
    html = Path(path).read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")
    for s in soup(["script", "style"]):
        s.decompose()
    return soup.get_text(separator="\n")


def _extract_epub(path):
    try:
        import ebooklib
        from ebooklib import epub
        from bs4 import BeautifulSoup
    except ImportError:
        raise ValueError("Для .epub нужны ebooklib и beautifulsoup4")
    book = epub.read_epub(path)
    parts = []
    for item in book.get_items():
        if item.get_type() == ebooklib.ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_content(), "html.parser")
            parts.append(soup.get_text(separator="\n"))
    return "\n\n".join(parts)


def _is_int(v):
    try:
        int(v)
        return True
    except (ValueError, TypeError):
        return False


def _is_float(v):
    try:
        float(v)
        return True
    except (ValueError, TypeError):
        return False


def _infer_dtypes(header, data):
    result = {}
    for i, col in enumerate(header):
        vals = [row[i] for row in data[:100] if i < len(row) and row[i]]
        if not vals:
            result[col] = "empty"
        elif all(_is_int(v) for v in vals):
            result[col] = "int"
        elif all(_is_float(v) for v in vals):
            result[col] = "float"
        else:
            result[col] = "str"
    return result


def _extract_csv_struct(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        rows = list(csv.reader(f))
    if not rows:
        return "", {}
    header = rows[0]
    data = rows[1:]
    text_lines = [", ".join(header)]
    for r in data[:2000]:
        text_lines.append(", ".join(r))
    text = "\n".join(text_lines)
    metadata = {
        "format": "csv",
        "columns": header,
        "row_count": len(data),
        "dtypes": _infer_dtypes(header, data),
        "sample": data[:5],
    }
    return text, metadata


def _extract_json_struct(path):
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Некорректный JSON: {e}")
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if isinstance(data, dict):
        metadata = {"format": "json_object", "keys": list(data.keys()), "size": len(data)}
    elif isinstance(data, list):
        metadata = {
            "format": "json_array",
            "length": len(data),
            "item_keys": list(data[0].keys()) if data and isinstance(data[0], dict) else None,
        }
    else:
        metadata = {"format": "json_scalar", "type": type(data).__name__}
    return text, metadata


TEXT_EXTRACTORS = {
    ".txt": _extract_txt,
    ".md": _extract_md,
    ".markdown": _extract_md,
    ".pdf": _extract_pdf,
    ".docx": _extract_docx,
    ".html": _extract_html,
    ".htm": _extract_html,
    ".epub": _extract_epub,
    ".png": _extract_image,
    ".jpg": _extract_image,
    ".jpeg": _extract_image,
    ".tiff": _extract_image,
    ".bmp": _extract_image,
}


def parse_file(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Файл не найден: {path}")

    suffix = p.suffix.lower()
    text = ""
    structured = {}

    extraction_method = None
    if suffix == ".csv":
        text, structured = _extract_csv_struct(str(p))
    elif suffix == ".json":
        text, structured = _extract_json_struct(str(p))
    elif suffix == ".pdf":
        text, extraction_method = extract_text_with_ocr_fallback(str(p))
    elif suffix in TEXT_EXTRACTORS:
        text = TEXT_EXTRACTORS[suffix](str(p))
    else:
        supported = sorted(TEXT_EXTRACTORS.keys()) + [".csv", ".json"]
        raise ValueError(f"Неподдерживаемый формат: {suffix}. Поддерживаются: {', '.join(supported)}")

    if not text.strip():
        raise ValueError(f"Не удалось извлечь текст из {path}")

    chunks = chunk_text(text)
    return {
        "title": p.stem,
        "path": str(p.resolve()),
        "file_type": suffix.lstrip("."),
        "text": text,
        "chunks": chunks,
        "char_count": len(text),
        "chunk_count": len(chunks),
        "structured": structured,
        "extraction_method": extraction_method,
    }
