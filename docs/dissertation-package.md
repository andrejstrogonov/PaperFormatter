# Комплект документов диссертационного проекта

Команда `phdblender build-package package.json` загружает структуру в Neo4j,
тексты в MongoDB, правила оформления в SQLite и создает DOCX-файлы в
`output/dissertation_package`. Для внешних баз установите `pip install
phdblender[databases]`, запустите Neo4j и MongoDB и при необходимости задайте
`NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD` и `MONGODB_URI`. Учетные данные
не следует записывать в манифест.

Пример `package.json`:

```json
{
  "version": 1,
  "supervisor": {
    "id": "supervisor-1",
    "name": "Фамилия Имя Отчество",
    "degree": "доктор наук",
    "academic_title": "профессор",
    "affiliation": "Организация",
    "description": "Краткое описание научного руководителя",
    "research_interests": ["Тема исследования"]
  },
  "candidate": {
    "id": "candidate-1",
    "name": "Фамилия Имя Отчество"
  },
  "council": {
    "id": "council-1",
    "name": "Диссертационный совет",
    "organization": "Организация",
    "specialty": "Научная специальность",
    "members": [
      {
        "id": "member-1",
        "name": "Фамилия Имя Отчество",
        "role": "председатель",
        "affiliation": "Организация"
      }
    ],
    "relations": [
      {
        "from": "supervisor-1",
        "to": "member-1",
        "type": "COLLEAGUE_OF",
        "description": "Описание связи"
      }
    ]
  },
  "documents": [
    {
      "id": "research-text",
      "title": "Текст исследования",
      "path": "texts/research.md",
      "kind": "chapter"
    }
  ]
}
```

Для документа укажите `path` на файл `.md` или `.txt` рядом с манифестом либо
вложенный в его каталог, или передайте содержимое через поле `text`. Идентификаторы
связей должны совпадать с идентификаторами научрука, соискателя или членов совета.
Типы связей: `CHAIRS`, `COLLEAGUE_OF`, `COAUTHORED_WITH`, `EXPERT_OF`,
`SECRETARY_OF`, `RELATED_TO`.

Профили `gost-thesis` (ГОСТ Р 7.0.11-2011 и ГОСТ Р 7.0.100-2018) и `gost-report`
(ГОСТ 7.32-2017 и ГОСТ Р 7.0.100-2018) сохраняются в SQLite. Выберите профиль
параметром `--standard`. Значения форматирования являются базовыми: локальные
требования организации/совета необходимо сверить отдельно. Для генерации Word
без подключений к хранилищам используйте `--offline`.

Исходник схемы SQLite находится в `src/phdblender/sql/schema.sql`, каталог
именованных запросов — в `src/phdblender/sql/queries.sql`, а начальные данные
профилей ГОСТ — в `src/phdblender/sql/gost_rules.sql`. При инициализации базы
профили ГОСТ применяются повторно и без дублирования записей.
