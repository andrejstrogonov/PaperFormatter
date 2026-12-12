import pytest
from conftest import REPO_ROOT

from phdblender import rules_db
from phdblender.latexlite import clean_inline_math, latex_to_text
from phdblender.md2docx import parse_blocks

SAMPLE = """# ТЕСТОВАЯ СТАТЬЯ

**УДК:** `004.42`

## Введение

Первый абзац с **жирным** и *курсивом* и кодом `ast`.

\\[
S = \\frac{\\sum_i A(m_i)}{|M(s)|}
\\]

![Рисунок 1](../figures/fig1_architecture.png)

**Рисунок 1 — Тестовая подпись**

| Файл | Строки |
|---|---:|
| `main.py` | 288 |
| `test.py` | 100 |

## Список литературы

1. Первый источник. DOI: 10.0000/test.
2. Второй источник.
"""


@pytest.fixture()
def db(tmp_path):
    conn = rules_db.init_db(tmp_path / "rules.db")
    yield conn
    conn.close()


def test_parse_blocks_kinds():
    blocks = parse_blocks(SAMPLE)
    kinds = [kind for kind, _ in blocks]
    assert kinds.count("heading") == 3
    assert "image" in kinds
    assert "table" in kinds
    assert "formula" in kinds


def test_latex_to_text():
    assert latex_to_text(r"\frac{a}{b}") == "(a)/(b)"
    assert latex_to_text(r"\mu_{ik}") == "\u03bc\u1d62\u2096"

def test_clean_inline_math():
    assert clean_inline_math(r"(P = \{f_1\}\)") == "(P = {f_1})"
    assert "\\[" not in clean_inline_math(r"\[x\]")


def test_convert_sample(tmp_path, db):
    from phdblender.md2docx import convert_markdown
    out = tmp_path / "out.docx"
    convert_markdown(SAMPLE, out, db, profile="template", base_dir=tmp_path)
    assert out.exists()

    from docx import Document
    doc = Document(str(out))
    style_names = {p.style.name for p in doc.paragraphs}
    assert "$_Статья_название" in style_names
    assert "$_Раздел_название_с_номером" in style_names
    assert "$_Абзац_(обычный)" in style_names
    assert "$_Список_литературы" in style_names
    assert len(doc.tables) == 1
    assert doc.tables[0].rows[0].cells[0].text == "Файл"


def test_convert_real_article(tmp_path, db):
    from docx import Document

    from phdblender.md2docx import convert_markdown
    source = REPO_ROOT / "data/papers/agent_ai_paper/paper/vak_article_2.md"
    if not source.exists():
        pytest.skip("real article not found")
    out = tmp_path / "vak_article.docx"
    convert_markdown(source.read_text(encoding="utf-8"), out, db,
                     profile="journal", base_dir=source.parent)
    doc = Document(str(out))
    assert len(doc.tables) >= 2
    # все 6 рисунков второй статьи встроены в Word после починки путей
    assert len(doc.inline_shapes) == 6


def test_check_figures_reports_broken(tmp_path):
    from phdblender.md2docx import check_figures

    (tmp_path / "figures").mkdir()
    (tmp_path / "figures" / "fig1.png").write_bytes(b"x")
    md = ("![Рисунок 1](figures/fig1.png)\n\n"
          "![Рисунок 2](figures/missing.png)\n\n"
          "![Рисунок 3](figures/fig1.png)\n")
    results = check_figures(md, base_dir=tmp_path)
    assert len(results) == 3
    by_ref = {ref: exists for _alt, ref, exists, _path in results}
    assert by_ref["figures/fig1.png"] is True
    assert by_ref["figures/missing.png"] is False


def test_convert_txt_cli(tmp_path):
    from docx import Document

    from phdblender.cli import main
    from phdblender.rules_db import init_db

    db_path = tmp_path / "rules.db"
    init_db(db_path).close()
    source = tmp_path / "article.txt"
    source.write_text("Заголовок статьи\n\nПервый абзац текста.\n\nВторой абзац.\n", encoding="utf-8")
    out = tmp_path / "article.docx"

    assert main(["convert", "--db", str(db_path), str(source), "-o", str(out)]) == 0

    texts = [p.text for p in Document(str(out)).paragraphs]
    assert "Первый абзац текста." in texts
    assert "Второй абзац." in texts
