import pytest

pytest.importorskip("PyQt6")

from conftest import REPO_ROOT

from paperformatter import rules_db, ui

SAMPLE = """# СТАТЬЯ

## Введение
Актуальность связана с языковыми моделями и машинным обучением.

## Эксперимент
Предложена новая архитектура, получен результат 0,87 и 45 мутантов.

## Список литературы

1. Yu Y. Large Language Models // ACM. 2025. DOI: 10.1/1.
"""


@pytest.fixture()
def window(qapp, tmp_path):
    win = ui.MainWindow(db_path=tmp_path / "rules.db")
    yield win
    win.close()


def test_editor_and_gauges_exist(window):
    assert window.editor is not None
    for gauge in (window.score_board.relevance_gauge,
                  window.score_board.novelty_gauge,
                  window.score_board.borrowing_gauge):
        assert 0 <= gauge.value <= 100
    tabs = {window.tabs.tabText(i) for i in range(window.tabs.count())}
    assert {"Текст (.md / .txt)", "Рисунки", "Литература",
            "Правила (шаблон)"} <= tabs


def test_metrics_update_on_text(window):
    window.editor.setPlainText(SAMPLE)
    result = window.refresh_metrics(animate=False)
    board = window.score_board
    assert result["relevance"]["score"] == board.relevance_gauge.value
    assert result["novelty"]["score"] == board.novelty_gauge.value
    assert result["borrowing"]["percent"] == board.borrowing_gauge.value


def test_save_and_load_md_and_txt(window, tmp_path):
    window.editor.setPlainText(SAMPLE)
    md = tmp_path / "article.md"
    window._write_document(md)
    assert md.read_text(encoding="utf-8") == SAMPLE
    txt = tmp_path / "article.txt"
    window._write_document(txt)
    assert txt.exists()
    window.editor.clear()
    window.load_file(md)
    assert "СТАТЬЯ" in window.editor.toPlainText()


def test_append_figure(window, tmp_path):
    md = tmp_path / "article.md"
    md.write_text("# T\n\n## Список литературы\n\n1. А.\n", encoding="utf-8")
    window.load_file(md)
    image = REPO_ROOT / "data/papers/agent_ai_paper/figures/fig1_architecture.png"
    ref = window.insert_figure(image)
    assert ref == "figures/fig1_architecture.png"
    assert (tmp_path / "figures/fig1_architecture.png").exists()
    assert "![Рисунок 1](figures/fig1_architecture.png)" in window.editor.toPlainText()
    window.reload_figure_list()
    assert window.figures_list.count() == 1


def test_append_reference_renumbers(window):
    window.editor.setPlainText(
        "# T\n\n## Список литературы\n\n1. Первый.\n")
    number = window.append_reference("Второй источник.")
    assert number == 2
    assert "2. Второй источник." in window.editor.toPlainText()
    assert window.references_list.count() == 2


def test_append_reference_creates_section(window):
    window.editor.setPlainText("# T\n\nВведение без библиографии.\n")
    window.append_reference("Единственный источник.")
    assert "## Список литературы" in window.editor.toPlainText()
    assert "1. Единственный источник." in window.editor.toPlainText()


def test_rules_table_editable(window):
    assert window.rules_table.rowCount() > 0
    changed = False
    for i in range(window.rules_table.rowCount()):
        if window.rules_table.item(i, 1).text() == "margin_left_cm":
            window.rules_table.item(i, 2).setText("2.5")
            changed = True
            break
    assert changed
    window.save_rules_table()
    rules = rules_db.get_flat_rules(window.conn, window.current_profile())
    assert rules["margin_left_cm"] == "2.5"


def test_skeleton_from_template(window):
    window.editor.setPlainText("")
    text = window.skeleton_text()
    assert "УДК" in text
    assert "## Введение" in text


def test_convert_to_word(window, tmp_path):
    md = tmp_path / "article.md"
    md.write_text(SAMPLE, encoding="utf-8")
    window.load_file(md)
    out = window.convert_to_word()
    assert out is not None and out.exists()


def test_write_report_file(window, tmp_path):
    window.editor.setPlainText(SAMPLE)
    window.refresh_metrics(animate=False)
    report = tmp_path / "report.md"
    window.write_report(report)
    content = report.read_text(encoding="utf-8")
    assert "Актуальность" in content
    assert "Заимствования" in content
    assert window.report_path_edit.text() == str(report)


def test_cli_module_exposes_run():
    assert callable(ui.run)


def test_run_entrypoint_exists():
    from paperformatter.ui import run  # noqa: F401
    from paperformatter.ui.main_window import PaperFormatterWindow
    assert PaperFormatterWindow is ui.MainWindow
