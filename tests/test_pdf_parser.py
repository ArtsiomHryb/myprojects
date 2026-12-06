import tempfile
from pathlib import Path
import pytest
import fitz
from core.tools.pdf_parser import extract_text, chunk_text, parse_pdf


def make_pdf(path: Path, text: str):
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()


@pytest.fixture
def tmp_pdf():
    tmp = Path(tempfile.mkdtemp())
    pdf_path = tmp / "test_book.pdf"
    make_pdf(pdf_path, "This is a test document. " * 50)
    return pdf_path


def test_extract_text(tmp_pdf):
    text = extract_text(str(tmp_pdf))
    assert "test document" in text
    assert "[Страница 1]" in text


def test_chunk_text_basic():
    text = "a" * 5000
    chunks = chunk_text(text, chunk_size=2000, overlap=200)
    assert len(chunks) >= 2
    assert all(len(c) <= 2000 for c in chunks)


def test_chunk_text_empty():
    assert chunk_text("") == []


def test_chunk_text_short():
    chunks = chunk_text("short text", chunk_size=2000)
    assert len(chunks) == 1
    assert chunks[0] == "short text"


def test_parse_pdf(tmp_pdf):
    result = parse_pdf(str(tmp_pdf))
    assert result["title"] == "test_book"
    assert result["char_count"] > 0
    assert result["chunk_count"] >= 1
    assert "test document" in result["text"]


def test_parse_missing_file():
    with pytest.raises(FileNotFoundError):
        parse_pdf("/nonexistent/file.pdf")


def test_parse_wrong_extension(tmp_pdf):
    fake = Path(str(tmp_pdf).replace(".pdf", ".txt"))
    fake.write_text("not a pdf")
    with pytest.raises(ValueError):
        parse_pdf(str(fake))
