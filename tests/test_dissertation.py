import pytest

from phdblender import dissertation
from phdblender.dissertation import (
    ARTICLE,
    PATENT,
    REVIEW,
    SOFTWARE,
    DissertationPlan,
    SourceDoc,
    assemble_dissertation,
    check_plan,
    classify_path,
    load_sources,
    select_sources,
)


def _source(kind, title, text="Текст исходника."):
    return SourceDoc(kind=kind, title=title, text=text)


@pytest.fixture()
def sources(tmp_path):
    files = {
        "vak_article_1.md": (ARTICLE, "# Статья 1\n\nТекст статьи."),
        "vak_article_2.md": (ARTICLE, "# Статья 2\n\nТекст статьи."),
        "patent_01.md": (PATENT, "# Патент 1\n\nТекст патента."),
        "software_01.md": (SOFTWARE, "# Программа 1\n\nТекст программы."),
        "review_opponent_1.md": (REVIEW, "# Отзыв 1\n\nТекст отзыва."),
    }
    for name, (kind, text) in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return load_sources(tmp_path)


def test_classify_path_by_filename():
    assert classify_path("vak_article_1.md") == ARTICLE
    assert classify_path("patent_02.md") == PATENT
    assert classify_path("software_01.md") == SOFTWARE
    assert classify_path("review_opponent_1.md") == REVIEW


def test_classify_path_defaults_to_article():
    assert classify_path("notes.md") == ARTICLE


def test_load_sources_splits_by_kind(sources):
    by_kind = {kind: [s for s in sources if s.kind == kind]
               for kind in dissertation.KIND_ORDER}
    assert len(by_kind[ARTICLE]) == 2
    assert len(by_kind[PATENT]) == 1
    assert len(by_kind[SOFTWARE]) == 1
    assert len(by_kind[REVIEW]) == 1


def test_check_plan_detects_shortage(sources):
    plan = DissertationPlan(articles_count=5)
    errors = check_plan(plan, sources).errors
    assert errors and "доступно" in errors[0]


def test_check_plan_detects_empty_selection(sources):
    assert check_plan(DissertationPlan(), sources).errors


def test_check_plan_ok(sources):
    plan = DissertationPlan(include_articles=True, articles_count=2,
                            include_reviews=True, reviews_count=1)
    assert check_plan(plan, sources).ok


def test_select_sources_limits_counts(sources):
    plan = DissertationPlan(articles_count=1, include_reviews=True,
                            reviews_count=1)
    selected = select_sources(plan, sources)
    assert len(selected[ARTICLE]) == 1
    assert len(selected[REVIEW]) == 1
    assert len(selected[PATENT]) == 0


def test_assemble_dissertation_structure(sources):
    plan = DissertationPlan(
        title="Тестовая диссертация", author="Иванов И. И.",
        specialty="2.3.1",
        include_articles=True, articles_count=2,
        include_patents=True, patents_count=1,
        include_software=True, software_count=1,
        include_reviews=True, reviews_count=1)
    markdown = assemble_dissertation(plan, sources)
    assert "# Тестовая диссертация" in markdown
    assert "Иванов И. И." in markdown
    assert "## Оглавление" in markdown
    assert "## ВВЕДЕНИЕ" in markdown
    assert "## ЗАКЛЮЧЕНИЕ" in markdown
    assert "## ГЛАВА 1. Статья 1" in markdown
    assert "## ГЛАВА 2. Статья 2" in markdown
    assert "## РЕЗУЛЬТАТЫ, ЗАЩИЩЁННЫЕ ПАТЕНТАМИ" in markdown
    assert "## ЗАРЕГИСТРИРОВАННЫЕ ПРОГРАММЫ ДЛЯ ЭВМ" in markdown
    assert "## ПРИЛОЖЕНИЕ. ОТЗЫВЫ ОППОНЕНТОВ" in markdown
    assert "Текст статьи." in markdown
    assert "Текст отзыва." in markdown


def test_assemble_respects_counts_and_flags(sources):
    plan = DissertationPlan(include_articles=True, articles_count=1)
    markdown = assemble_dissertation(plan, sources)
    assert "## ГЛАВА 1. Статья 1" in markdown
    assert "ГЛАВА 2" not in markdown
    assert "ПАТЕНТ" not in markdown
    assert "ОТЗЫВ" not in markdown


def test_assemble_raises_on_shortage(sources):
    plan = DissertationPlan(include_articles=True, articles_count=10)
    with pytest.raises(ValueError):
        assemble_dissertation(plan, sources)
