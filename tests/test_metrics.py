from paperformatter import metrics

GOOD = """# СТАТЬЯ

## Введение
Актуальность работы обусловлена развитием больших языковых моделей и
нейросетей для автоматизации качества программ. Машинное обучение и
мутационные подходы применяются всё активнее.

## Эксперимент
Предложена новая архитектура, в отличие от аналогов. Разработан модуль,
получен результат: точность составила 0,87, прирост 12,5%. Обнаружено
45 объектов. Описание ограничено одним проектом.

## Обсуждение
Метод показывает прирост, но не подтверждает полноту тестов.

## Заключение
Разработана система.

## Список литературы

1. Yu Y. Fine-Tuning Large Language Models // ACM TOSEM. 2025. DOI: 10.1145/1.
2. Petrov A. Мутационное тестирование // Вопросы. 2024. DOI: 10.1000/2.
3. Ivanov B. Анализ кода // Журнал. 2023. DOI: 10.1000/3.
4. Smirnov V. Нейросети в разработке. 2022.
5. Orlova E. Качество ПО. 2026.
"""

CLICHE_TEXT = """# Статья

Актуальность темы неоспорима. В настоящее время в современном мире
научно-технический прогресс играет важную роль. Как известно, на сегодняшний
день необходимо отметить, что широкая распространённость технологий
приобретает особое значение. В данной статье рассматривается вопрос.
В заключение следует отметить, что на протяжении последних лет вопрос
остаётся открытым. Актуальность темы остаётся высокой.
"""


def test_reference_parsing():
    entries = metrics.reference_entries(GOOD)
    assert len(entries) == 5
    years = metrics.reference_years(GOOD)
    assert 2025 in years and 2018 not in years


def test_relevance_scores_recent_sources():
    result = metrics.analyze(GOOD, now_year=2026)
    assert 40 < result["relevance"]["score"] <= 100


def test_novelty_scores_markers():
    result = metrics.analyze(GOOD, now_year=2026)
    assert result["novelty"]["score"] > 50


def test_cliche_text_is_flagged_as_borrowed():
    clean = "В таблице 1 приведено 45 мутантов, из них 12 исполнены. " \
            "Метод возвращает 0,87 точности при пороге 1/c." * 3
    result_clean = metrics.analyze(clean * 4)
    result_cliche = metrics.analyze(CLICHE_TEXT * 3)
    assert result_cliche["borrowing"]["percent"] > result_clean["borrowing"]["percent"]


def test_corpus_overlap_raises_borrowing():
    base = "Разработан оригинальный метод анализа кода с числами 42 и 17. " * 5
    twin = base + "Дополнительные уникальные слова для расхождения тексту " * 8
    alone = metrics.analyze(twin)
    with_corpus = metrics.analyze(twin, corpus_texts=[base])
    assert with_corpus["borrowing"]["percent"] >= alone["borrowing"]["percent"]


def test_empty_text_is_safe():
    result = metrics.analyze("")
    assert result["relevance"]["score"] == 0
    assert result["novelty"]["score"] == 0
    assert result["borrowing"]["percent"] == 0


def test_interpret_bands():
    assert metrics.interpret_score(80) == "высокий"
    assert metrics.interpret_score(55) == "средний"
    assert metrics.interpret_score(20) == "низкий"
    assert metrics.interpret_borrowing(10) == "низкий"
    assert metrics.interpret_borrowing(20) == "умеренный"
    assert metrics.interpret_borrowing(50) == "высокий"


def test_report_text_contains_all_metrics():
    result = metrics.analyze(GOOD, now_year=2026)
    report = metrics.report_text(result, source="x.md", profile="journal")
    assert "Актуальность" in report
    assert "Новизна" in report
    assert "Заимствования" in report
    assert "Методика" in report
