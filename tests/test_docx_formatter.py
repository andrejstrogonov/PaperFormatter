"""Тесты форматирования готового .docx по правилам (docx_formatter)."""
import pytest
from docx import Document

from phdblender import rules_db
from phdblender.docx_formatter import (
    describe_document,
    document_preview,
    format_document,
    format_report_text,
)


# Разрешаем погрешность из-за хранения размеров страницы в twips.
def cm(value):
    return pytest.approx(value, abs=0.01)


def make_docx(tmp_path, name="in.docx"):
    doc = Document()
    doc.add_paragraph("Первый абзац статьи")
    doc.add_paragraph("Второй абзац статьи")
    path = tmp_path / name
    doc.save(str(path))
    return path


def make_conn(tmp_path):
    return rules_db.init_db(tmp_path / "rules.db")


def test_format_applies_page_setup(tmp_path):
    path = make_docx(tmp_path)
    conn = make_conn(tmp_path)
    out, report = format_document(path, conn, profile="template")
    formatted = Document(str(out))
    section = formatted.sections[0]
    assert section.page_width.cm == cm(14.8)
    assert section.left_margin.cm == cm(2.0)
    assert section.right_margin.cm == cm(1.8)
    assert out.name == "in_formatted.docx"
    assert any("Геометрия страницы" in line for line in report)


def test_format_applies_journal_profile(tmp_path):
    path = make_docx(tmp_path)
    conn = make_conn(tmp_path)
    out, _report = format_document(path, conn, profile="journal")
    section = Document(str(out)).sections[0]
    assert section.page_width.cm == cm(21.0)
    assert section.left_margin.cm == cm(3.0)


def test_format_applies_normal_font(tmp_path):
    path = make_docx(tmp_path)
    conn = make_conn(tmp_path)
    out, _report = format_document(path, conn, profile="journal")
    doc = Document(str(out))
    normal = doc.styles["Normal"]
    assert normal.font.name == "Times New Roman"
    assert normal.font.size.pt == 14
    assert normal.paragraph_format.line_spacing == 1.5
    assert normal.paragraph_format.first_line_indent.cm == cm(1.25)


def test_format_writes_report_text(tmp_path):
    path = make_docx(tmp_path)
    conn = make_conn(tmp_path)
    out, report = format_document(path, conn, profile="template")
    text = format_report_text(out, report)
    assert "Отчёт о форматировании" in text
    assert "Переоформлено абзацев: 2" in text
    assert str(out) in text


def test_describe_and_preview(tmp_path):
    path = make_docx(tmp_path)
    conn = make_conn(tmp_path)
    out, _report = format_document(path, conn, profile="template")
    info = describe_document(out)
    assert info["paragraphs"] == 2
    assert info["tables"] == 0
    assert info["page"]["width_cm"] == cm(14.8)
    preview = document_preview(out)
    assert ("Normal", "Первый абзац статьи") in preview
