# PaperFormatter

Генератор статей ВАК по правилам журналов: правила хранятся в SQLite,
статья пишется в Markdown и конвертируется в Word (.docx) с готовым
оформлением.

## Возможности

- **База правил в SQLite** (`data/vak_rules.db`): страница, поля, шрифты,
  стили, структура статьи и ГОСТ-шаблоны библиографии. Два профиля:
  - `template` — правила, восстановленные из `data/VAKrules/TemplateFCSVSU.doc`
    (формат A5, поля 2,0/1,8/1,5/2,65 см, Times New Roman 14 пт,
    стили `$_…`, ГОСТ 7.1-2003);
  - `journal` — правила журнала «Научно-технический вестник Поволжья»
    (A4, TNR 14 пт, интервал 1,5, поля 3/2/2/2 см, 6–15 страниц,
    ГОСТ Р 7.0.5-2008).
- **Генератор статьи**: скелет статьи по разделам из базы (УДК,
  название, авторы, аннотации и ключевые слова на двух языках,
  обязательные разделы, список литературы).
- **Конвертер Markdown → Word**: заголовки, абзацы, рисунки с подписями,
  таблицы, формулы (LaTeX → Unicode), списки, гиперссылки, авто-нумерация
  разделов — с применением стилей шаблона.

## Установка

```cmd
pip install -e .
```

Требуется Python 3.10+ и пакет `python-docx` (ставится автоматически).

## Использование

```cmd
:: создать/пересоздать базу правил
python -m paperformatter init-db --force

:: показать правила профиля
python -m paperformatter show --profile template

:: сгенерировать скелет статьи
python -m paperformatter generate --profile journal ^
    --author "Иванов Иван Иванович" -o article.md

:: сконвертировать статью в Word
python -m paperformatter convert --profile journal article.md -o article.docx
python -m paperformatter convert --profile template article.md -o article_A5.docx
```

Параметр `--no-numbering` отключает автоматическую нумерацию разделов.

## Управление правилами

Правила редактируются обычным SQL:

```sql
:: изменить левое поле журнала
sqlite3 data/vak_rules.db "UPDATE rules SET value='2.5'
    WHERE profile='journal' AND category='page' AND name='margin_left_cm'";

:: изменить кегль названия статьи в шаблоне
sqlite3 data/vak_rules.db "UPDATE styles SET size_pt=12
    WHERE profile='template' AND name='$_Статья_название'";
```

Таблицы: `meta`, `rules`, `styles`, `sections`, `reference_types`.

## Конвертация в Word

| Элемент Markdown | Стиль Word |
|---|---|
| `# Заголовок` | `$_Статья_название` |
| `## Раздел` | `$_Раздел_название_с_номером` (авто-нумерация) |
| Абзац | `$_Абзац_(обычный)` |
| `![Рисунок N](путь)` | `$_Рисунок` + `$_Рисунок_название_с_номером` |
| `**Таблица N — …**` + pipe-таблица | `$_Таблица_название` + `$_Таблица_содержимое` |
| `\[ … \]` (LaTeX) | `$_Формула` (Unicode) |
| `1. …` в разделе литературы | `$_Список_литературы` |
| Ссылки `[текст](URL)` | гиперссылки Word |

Проверено: оба профиля открываются в Microsoft Word без ошибок
(экспорт через COM: 23 стр. A4 / 32 стр. A5 на текущем черновике).

## Структура проекта

```
src/paperformatter/   пакет: rules_db, generator, md2docx, latexlite, cli
scripts/              извлечение правил из TemplateFCSVSU.doc
data/VAKrules/        исходный шаблон .doc и дамп структуры
data/papers/          статьи в Markdown и сконвертированные .docx
tests/                pytest: 16 тестов
```

## Тесты

```cmd
python -m pytest tests -q
```
