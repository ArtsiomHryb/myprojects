import tempfile
from pathlib import Path
import pytest
import fitz
from core.tools.pdf_parser import extract_text_with_ocr_fallback, parse_pdf


def _make_text_pdf(path, text):
    doc = fitz.open()
    page = doc.new_page()
    # insert_textbox переносит текст по строкам внутри прямоугольника.
    # insert_text обрезает текст по правому краю страницы (не переносит),
    # из-за чего длинный текст не попадает в PDF полностью.
    page.insert_textbox(fitz.Rect(72, 72, 520, 780), text, fontsize=11)
    doc.save(str(path))
    doc.close()


def _make_blank_pdf(path):
    doc = fitz.open()
    doc.new_page()
    doc.save(str(path))
    doc.close()


@pytest.fixture
def tmp_dir():
    return Path(tempfile.mkdtemp())


def test_text_layer_detected(tmp_dir):
    p = tmp_dir / "text.pdf"
    _make_text_pdf(p, "This PDF has a real text layer. " * 20)
    text, source = extract_text_with_ocr_fallback(str(p))
    assert source == "text_layer"
    assert "real text layer" in text


def test_blank_pdf_triggers_ocr_or_returns_empty(tmp_dir):
    p = tmp_dir / "blank.pdf"
    _make_blank_pdf(p)
    text, source = extract_text_with_ocr_fallback(str(p))
    assert source in ("ocr", "empty", "text_layer_only")


def test_parse_pdf_returns_extraction_method(tmp_dir):
    p = tmp_dir / "normal.pdf"
    _make_text_pdf(p, "Normal text content. " * 30)
    result = parse_pdf(str(p))
    assert result["extraction_method"] == "text_layer"
    assert result["char_count"] > 0
