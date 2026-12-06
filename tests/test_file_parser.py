import json
import tempfile
from pathlib import Path
import pytest
from core.tools.file_parser import parse_file


@pytest.fixture
def tmp_dir():
    return Path(tempfile.mkdtemp())


def test_txt(tmp_dir):
    p = tmp_dir / "note.txt"
    p.write_text("Простой текст. " * 100, encoding="utf-8")
    r = parse_file(str(p))
    assert r["file_type"] == "txt"
    assert r["char_count"] > 0
    assert r["chunk_count"] >= 1


def test_md(tmp_dir):
    p = tmp_dir / "readme.md"
    p.write_text("# Заголовок\n\nПараграф текста.\n", encoding="utf-8")
    r = parse_file(str(p))
    assert r["file_type"] == "md"
    assert "Заголовок" in r["text"]


def test_csv_structure(tmp_dir):
    p = tmp_dir / "data.csv"
    p.write_text("id,name,price\n1,apple,100\n2,banana,150\n3,orange,200\n", encoding="utf-8")
    r = parse_file(str(p))
    s = r["structured"]
    assert s["format"] == "csv"
    assert s["columns"] == ["id", "name", "price"]
    assert s["row_count"] == 3
    assert s["dtypes"]["id"] == "int"
    assert s["dtypes"]["price"] == "int"
    assert s["dtypes"]["name"] == "str"
    assert len(s["sample"]) == 3


def test_json_object(tmp_dir):
    p = tmp_dir / "config.json"
    p.write_text('{"name": "test", "value": 42}', encoding="utf-8")
    r = parse_file(str(p))
    s = r["structured"]
    assert s["format"] == "json_object"
    assert "name" in s["keys"]


def test_json_array(tmp_dir):
    p = tmp_dir / "items.json"
    p.write_text('[{"id": 1, "x": 2}, {"id": 3, "x": 4}]', encoding="utf-8")
    r = parse_file(str(p))
    s = r["structured"]
    assert s["format"] == "json_array"
    assert s["length"] == 2
    assert s["item_keys"] == ["id", "x"]


def test_html(tmp_dir):
    p = tmp_dir / "page.html"
    p.write_text("<html><body><h1>Заголовок</h1><p>Текст.</p></body></html>", encoding="utf-8")
    r = parse_file(str(p))
    assert r["file_type"] == "html"
    assert "Заголовок" in r["text"]


def test_docx(tmp_dir):
    docx = pytest.importorskip("docx")
    p = tmp_dir / "doc.docx"
    doc = docx.Document()
    doc.add_paragraph("Тестовый параграф 1")
    doc.add_paragraph("Тестовый параграф 2")
    doc.save(str(p))
    r = parse_file(str(p))
    assert r["file_type"] == "docx"
    assert "Тестовый параграф 1" in r["text"]


def test_unsupported(tmp_dir):
    p = tmp_dir / "file.xyz"
    p.write_text("data")
    with pytest.raises(ValueError, match="Неподдерживаемый"):
        parse_file(str(p))


def test_missing(tmp_dir):
    with pytest.raises(FileNotFoundError):
        parse_file(str(tmp_dir / "nope.txt"))
