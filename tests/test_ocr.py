import tempfile
from pathlib import Path
import pytest
from PIL import Image, ImageDraw, ImageFont


def _tesseract_available():
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _make_test_image(path, text="HELLO WORLD"):
    img = Image.new("RGB", (600, 200), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 60)
    except Exception:
        font = ImageFont.load_default()
    draw.text((30, 60), text, fill="black", font=font)
    img.save(path)


@pytest.mark.skipif(not _tesseract_available(), reason="tesseract не установлен")
def test_ocr_image_basic():
    from core.tools.ocr import ocr_image
    tmp = Path(tempfile.mkdtemp())
    img_path = tmp / "test.png"
    _make_test_image(img_path, "HELLO WORLD")
    text = ocr_image(str(img_path))
    assert "HELLO" in text.upper() or "WORLD" in text.upper()


def test_ocr_image_missing():
    from core.tools.ocr import ocr_image
    with pytest.raises(Exception):
        ocr_image("/nonexistent/image.png")


@pytest.mark.skipif(not _tesseract_available(), reason="tesseract не установлен")
def test_file_parser_handles_image():
    from core.tools.file_parser import parse_file
    tmp = Path(tempfile.mkdtemp())
    img_path = tmp / "doc.png"
    _make_test_image(img_path, "TEST TEXT")
    r = parse_file(str(img_path))
    assert r["file_type"] == "png"
    assert r["char_count"] > 0
    # Tesseract с rus+eng часто путает латиницу с кириллицей (T→Т, E→Е, S→З, X→Х).
    # Проверяем оба варианта — это нормальное поведение OCR на смешанных алфавитах.
    upper = r["text"].upper()
    assert any(v in upper for v in ("TEST", "TEXT", "ТЕЗТ", "ТЕХТ")), \
        f"OCR вернул неожиданный текст: {r['text']!r}"
