"""Seed data extracted from data/VAKrules/TemplateFCSVSU.doc and journal rules.

Two profiles are stored in the SQLite rule base:

``template``  - rules recovered from TemplateFCSVSU.doc (A5 student
              collection: page size, margins, ``$_``-styles, GOST 7.1-2003).
``journal``   - rules of the target journal (ntvprt.ru): A4, Times New Roman
              14 pt, 1.5 spacing, margins 3/2/2/2 cm, 6-15 pages,
              GOST R 7.0.5-2008.
"""

PROFILES = ("template", "journal")

META = {
    "template": {
        "source": "data/VAKrules/TemplateFCSVSU.doc",
        "description": "Шаблон студенческого сборника (TemplateFCSVSU.doc)",
        "reference_standard": "ГОСТ 7.1-2003 / ГОСТ 7.82-2001",
    },
    "journal": {
        "source": "https://ntvprt.ru/rules (проверено 18.10.2026)",
        "description": "Правила журнала «Научно-технический вестник Поволжья»",
        "reference_standard": "ГОСТ Р 7.0.5-2008",
    },
}

RULES = {
    "template": [
        ("page", "page_format", "A5", "Формат листа"),
        ("page", "page_width_cm", "14.8", "Ширина страницы"),
        ("page", "page_height_cm", "21.0", "Высота страницы"),
        ("page", "margin_left_cm", "2.0", "Левое поле"),
        ("page", "margin_right_cm", "1.8", "Правое поле"),
        ("page", "margin_top_cm", "1.5", "Верхнее поле"),
        ("page", "margin_bottom_cm", "2.65", "Нижнее поле"),
        ("font", "font_name", "Times New Roman", "Основной шрифт"),
        ("font", "font_size_pt", "14", "Кегль основного текста"),
        ("font", "line_spacing", "1.0", "Межстрочный интервал"),
        ("paragraph", "first_line_indent_cm", "1.25", "Абзацный отступ (Normal)"),
        ("figures", "figure_max_width_cm", "11", "Ширина рисунка не должна превышать 11 см"),
        ("figures", "figure_min_dpi", "200", "Разрешение рисунков JPEG/TIF"),
        ("tables", "table_max_width_cm", "11", "Ширина таблицы не должна превышать 11 см"),
        ("formulas", "editor", "Microsoft Equation 3.0 / MathType (OLE-объекты)",
         "Стандартные формулы MS Word использовать нельзя"),
        ("text", "pages_min", "5", "Минимальный объем статьи"),
        ("text", "pages_max", "8", "Максимальный объем статьи"),
        ("text", "number_sections", "1", "Разделы нумеруются сквозно"),
        ("references", "brackets", "[1], [1-4]", "Ссылки в прямых скобках, нумерация сквозная"),
        ("references", "url_no_period", "1", "В конце URL-адреса точка не ставится"),
    ],
    "journal": [
        ("page", "page_format", "A4", "Формат листа"),
        ("page", "page_width_cm", "21.0", "Ширина страницы"),
        ("page", "page_height_cm", "29.7", "Высота страницы"),
        ("page", "margin_left_cm", "3.0", "Левое поле"),
        ("page", "margin_right_cm", "2.0", "Остальные поля"),
        ("page", "margin_top_cm", "2.0", "Верхнее поле"),
        ("page", "margin_bottom_cm", "2.0", "Нижнее поле"),
        ("font", "font_name", "Times New Roman", "Основной шрифт"),
        ("font", "font_size_pt", "14", "Кегль основного текста"),
        ("font", "line_spacing", "1.5", "Межстрочный интервал"),
        ("paragraph", "first_line_indent_cm", "1.25", "Абзацный отступ"),
        ("figures", "figure_max_width_cm", "16", "Ширина рисунка (полоса набора)"),
        ("figures", "figure_max_count", "4", "Не более четырех рисунков"),
        ("tables", "table_max_width_cm", "16", "Ширина таблицы"),
        ("text", "pages_min", "6", "Минимальный объем статьи"),
        ("text", "pages_max", "15", "Максимальный объем статьи"),
        ("text", "abstract_sentences", "3-5", "Объем каждой аннотации"),
        ("text", "keywords_count", "3-6", "Число ключевых слов"),
        ("text", "number_sections", "1", "Разделы нумеруются сквозно"),
        ("references", "brackets", "[1]", "Ссылки в квадратных скобках в порядке упоминания"),
    ],
}

# name, purpose, font, size_pt, bold, italic, alignment, first_line_cm, space_after_pt
STYLES = {
    "template": [
        ("$_Статья_название", "Название статьи", "Times New Roman", 11, 1, 0, "CENTER", None, 3),
        ("$_Автор", "ФИО и email авторов", "Times New Roman", 14, 0, 0, "RIGHT", 0, 6),
        ("$_Должность", "Степень, звание, должность", "Times New Roman", 10, 0, 0, "RIGHT", 0, 0),
        ("$_Организация", "Организация", "Times New Roman", 12, 0, 0, "CENTER", None, 6),
        ("$_Аннотация", "Аннотация", "Times New Roman", 14, 0, 1, "JUSTIFY", None, 6),
        ("$_Ключевые_слова", "Ключевые слова", "Times New Roman", 14, 0, 0, "JUSTIFY", None, 6),
        ("$_Раздел_название_с_номером", "Нумерованный раздел", "Times New Roman", 14, 1, 0, "LEFT", None, 6),
        ("$_Раздел_название_без_номера", "Раздел без номера", "Times New Roman", 14, 1, 0, "CENTER", None, 6),
        ("$_Абзац_(обычный)", "Основной текст", "Times New Roman", 14, 0, 0, "JUSTIFY", 0.75, 0),
        ("$_Абзац_с_маркером", "Маркированный список", "Times New Roman", 14, 0, 0, "JUSTIFY", 0.75, 0),
        ("$_Рисунок", "Сам рисунок", "Times New Roman", 14, 0, 0, "CENTER", 0, 4),
        ("$_Рисунок_название_с_номером", "Подпись к рисунку", "Times New Roman", 12, 0, 0, "CENTER", None, 6),
        ("$_Рисунок_пояснение", "Пояснение к рисунку", "Times New Roman", 12, 0, 1, "CENTER", None, 6),
        ("$_Таблица_название", "Название таблицы", "Times New Roman", 12, 0, 1, "CENTER", 0, 3),
        ("$_Таблица_содержимое", "Содержимое ячеек", "Times New Roman", 12, 0, 0, "LEFT", 0, 0),
        ("$_Формула", "Формула (по центру)", "Times New Roman", 14, 0, 0, "CENTER", 0, 1),
        ("$_Список_литературы", "Элемент списка литературы", "Times New Roman", 14, 0, 0, "JUSTIFY", None, 3),
        ("$_Листинг", "Код", "Courier New", 8, 0, 0, "LEFT", 0, 6),
    ],
    "journal": [
        ("$_Статья_название", "Название статьи", "Times New Roman", 14, 1, 0, "CENTER", None, 6),
        ("$_Автор", "ФИО и email авторов", "Times New Roman", 14, 0, 0, "RIGHT", 0, 6),
        ("$_Должность", "Степень, звание, должность", "Times New Roman", 14, 0, 0, "RIGHT", 0, 0),
        ("$_Организация", "Организация", "Times New Roman", 14, 0, 0, "CENTER", None, 6),
        ("$_Аннотация", "Аннотация", "Times New Roman", 14, 0, 1, "JUSTIFY", None, 6),
        ("$_Ключевые_слова", "Ключевые слова", "Times New Roman", 14, 0, 0, "JUSTIFY", None, 6),
        ("$_Раздел_название_с_номером", "Нумерованный раздел", "Times New Roman", 14, 1, 0, "LEFT", None, 6),
        ("$_Раздел_название_без_номера", "Раздел без номера", "Times New Roman", 14, 1, 0, "CENTER", None, 6),
        ("$_Абзац_(обычный)", "Основной текст", "Times New Roman", 14, 0, 0, "JUSTIFY", 1.25, 0),
        ("$_Абзац_с_маркером", "Маркированный список", "Times New Roman", 14, 0, 0, "JUSTIFY", 1.25, 0),
        ("$_Рисунок", "Сам рисунок", "Times New Roman", 14, 0, 0, "CENTER", 0, 4),
        ("$_Рисунок_название_с_номером", "Подпись к рисунку", "Times New Roman", 14, 0, 0, "CENTER", None, 6),
        ("$_Рисунок_пояснение", "Пояснение к рисунку", "Times New Roman", 14, 0, 1, "CENTER", None, 6),
        ("$_Таблица_название", "Название таблицы", "Times New Roman", 14, 0, 1, "CENTER", 0, 3),
        ("$_Таблица_содержимое", "Содержимое ячеек", "Times New Roman", 14, 0, 0, "LEFT", 0, 0),
        ("$_Формула", "Формула (по центру)", "Times New Roman", 14, 0, 0, "CENTER", 0, 3),
        ("$_Список_литературы", "Элемент списка литературы", "Times New Roman", 14, 0, 0, "JUSTIFY", None, 3),
        ("$_Листинг", "Код", "Courier New", 10, 0, 0, "LEFT", 0, 6),
    ],
}

# position, level, title, kind, numbered, prompt
SECTIONS = [
    (1, None, "УДК", "udk", 0, "[уточнить по тематике статьи]"),
    (2, 1, "Название статьи (RU)", "title", 0, "НАЗВАНИЕ СТАТЬИ ПРОПИСНЫМИ"),
    (3, None, "Сведения об авторах (RU)", "authors", 0,
     "[Фамилия Имя Отчество]\n[Степень, звание, должность]\n[Организация, адрес]\nE-mail: `[адрес автора]`"),
    (4, None, "Аннотация (RU)", "abstract", 0, "3–5 предложений о цели, методах и результатах."),
    (5, None, "Ключевые слова (RU)", "keywords", 0, "3–6 слов или словосочетаний через запятую."),
    (6, 1, "Название статьи (EN)", "title_en", 0, "ARTICLE TITLE IN CAPITALS"),
    (7, None, "Сведения об авторах (EN)", "authors_en", 0,
     "[Author Full Name]\n[Degree, title, position]\n[Organization, address]\nE-mail: `[author email]`"),
    (8, None, "Abstract (EN)", "abstract_en", 0, "3–5 sentences on purpose, methods and results."),
    (9, None, "Keywords (EN)", "keywords_en", 0, "3–6 keywords, comma separated."),
    (10, 2, "Введение", "section", 1, "Актуальность, цель и исследовательские вопросы."),
    (11, 2, "Обзор работ", "section", 1, "Сравнение с существующими подходами, ссылки [1], [2]."),
    (12, 2, "Теоретическая постановка", "section", 1, "Формальная постановка задачи, архитектура."),
    (13, 2, "Реализационная часть", "section", 1, "Детали реализации и ограничения."),
    (14, 2, "Экспериментальная часть", "section", 1, "Материал, методика, результаты, обсуждение."),
    (15, 2, "Заключение", "section", 1, "Выводы и направления дальнейшей работы."),
    (16, 2, "Список литературы", "references", 0,
     "Оформление по ГОСТ; ссылки в тексте в квадратных скобках в порядке упоминания."),
    (17, None, "Сведения об авторе", "author_info", 0,
     "[ФИО полностью, степень, звание, должность, организация, город, страна]"),
    (18, 2, "References", "references_en", 0, "Transliterated list of references."),
]

# type_name, pattern, example
REFERENCE_TYPES = [
    ("book_1_3_authors", "Фамилия, И. О. Название : учебник / И. О. Фамилия. – Город : Издательство, год. – N с.",
     "Кириллов, В. И. Логика : учебник / В. И. Кириллов. – М. : Проспект, 2009. – 233 с."),
    ("book_4plus_authors", "Название / И. О. Фамилия [и др.] ; отв. ред. И. О. Фамилия. – Город : Издательство, год. – N с.",
     "Философия : учебник / Н. С. Савкин [и др.]. – Саранск : Морд. ун-т, 2004. – 355 с."),
    ("journal_article", "Фамилия, И. О. Название статьи / И. О. Фамилия // Журнал. – Год. – Т. N, № M. – С. X-Y.",
     "Боголюбов, А. Н. О вещественных резонансах в волноводе / А. Н. Боголюбов, А. Л. Делицын // Вестник МГУ. Сер. 3. – 2001. – Т. 42, № 5. – С. 10-15."),
    ("conference_paper", "Фамилия, И. О. Название / И. О. Фамилия // Сб. тр. конференции. – Город, год. – С. X-Y.",
     "Моисеева, М. В. Японская мультипликация / М. В. Моисеева // Социокультурная миссия университета : сб. тр. – Екатеринбург, 2003. – С. 20-24."),
    ("patent", "Пат. N Российская Федерация, МПК X. Название / Заявитель и патентообладатель Фамилия И. О. – № заявки; заявл. дд.мм.гггг; опубл. дд.мм.гггг.",
     "Пат. 2187888 Российская Федерация, МПК7 H 04 В 1/38. Приемопередающее устройство / Чугаева В. И. – № 2000131736; заявл. 18.12.2000; опубл. 20.08.2002."),
    ("online_resource", "Название [Электронный ресурс] // Сайт. – Режим доступа: URL",
     "Электронный каталог ГПНТБ России [Электронный ресурс]. – Режим доступа: http://www.gpntb.ru/win/search/help/el-cat.html"),
    ("doi_article", "Авторы. Название // Журнал. Год. Vol. N, no. M. P. X-Y. DOI: 10.xxxx/xxxxx",
     "Yu Y., Rong G., Shen H. et al. Fine-Tuning Large Language Models // ACM TOSEM. 2025. Vol. 34, no. 1. Art. 14. DOI: 10.1145/3695993"),
]
