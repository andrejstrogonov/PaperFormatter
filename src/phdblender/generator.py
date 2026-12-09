"""VAK article skeleton generator.

Builds a Markdown draft of a VAK article from the section structure stored
in the SQLite rule base. Every generated block carries the style rules of
the selected profile (template or journal).
"""
import datetime

from .rules_db import get_reference_types, get_rules, get_sections


def generate_skeleton(conn, profile="template", author=None, title=None):
    """Return a Markdown string with the article skeleton."""
    rules = get_rules(conn, profile)
    sections = get_sections(conn, profile)
    text_rules = rules.get("text", {})
    pages = f"{text_rules.get('pages_min', '?')}–{text_rules.get('pages_max', '?')}"
    standard = get_rules(conn, profile).get("references", {}).get(
        "brackets", "[1]")
    reference_standard = conn.execute(
        "SELECT value FROM meta WHERE profile = ? AND key = 'reference_standard'",
        (profile,)).fetchone()
    reference_standard = reference_standard[0] if reference_standard else "ГОСТ"

    title = title or "НАЗВАНИЕ СТАТЬИ ПРОПИСНЫМИ БУКВАМИ"
    author = author or "[Фамилия Имя Отчество автора]"

    lines = []
    metadata_done = False
    for section in sections:
        kind, name, prompt = section["kind"], section["title"], section["prompt"]
        if kind == "udk":
            lines.append(f"**УДК:** `{prompt}`")
            lines.append("")
        elif kind == "title":
            lines.append(f"# {title}")
            lines.append("")
        elif kind == "title_en":
            lines.append("# ARTICLE TITLE IN CAPITALS")
            lines.append("")
        elif kind == "authors":
            lines.append(f"**{author}**  ")
            lines.append("**[Ученая степень, звание, должность]**  ")
            lines.append("**[Полное название организации, подразделение]**  ")
            lines.append("**[Почтовый адрес организации]**  ")
            lines.append("E-mail: `[адрес автора]`")
            lines.append("")
        elif kind == "authors_en":
            lines.append("**[Author Full Name]**  ")
            lines.append("**[Degree, title, position]**  ")
            lines.append("**[Full organization name, department]**  ")
            lines.append("E-mail: `[author email]`")
            lines.append("")
        elif kind == "abstract":
            lines.append(f"**Аннотация.** {prompt}")
            lines.append("")
        elif kind == "abstract_en":
            lines.append(f"**Abstract.** {prompt}")
            lines.append("")
        elif kind == "keywords":
            lines.append(f"**Ключевые слова:** {prompt}")
            lines.append("")
        elif kind == "keywords_en":
            lines.append(f"**Keywords:** {prompt}")
            lines.append("")
        elif kind == "section":
            lines.append(f"## {name}")
            lines.append("")
            lines.append(prompt)
            lines.append("")
        elif kind == "references":
            if not metadata_done:
                _append_requirements(lines, pages, standard, reference_standard)
                metadata_done = True
            lines.append(f"## {name}")
            lines.append("")
            for ref_type in get_reference_types(conn):
                lines.append(f"<!-- {ref_type['type_name']}: {ref_type['pattern']} -->")
            lines.append("1. [Первый источник по стандарту " + reference_standard + "]")
            lines.append("")
        elif kind == "author_info":
            lines.append(f"**Сведения об авторе:** `{prompt}`")
            lines.append("")

    _append_footer(lines, profile)
    header = (
        f"<!-- Профиль правил: {profile}; "
        f"сгенерировано {datetime.date.today().isoformat()}; "
        f"объем: {pages} страниц -->"
    )
    return header + "\n\n" + "\n".join(lines).strip() + "\n"


def _append_requirements(lines, pages, brackets, reference_standard):
    lines.append("**Требования профиля:**")
    lines.append("")
    lines.append(f"- объем статьи: {pages} страниц;")
    lines.append(f"- ссылки в тексте: {brackets} в порядке упоминания;")
    lines.append(f"- список литературы: {reference_standard}.")
    lines.append("")


def _append_footer(lines, profile):
    lines.append("---")
    lines.append("")
    lines.append(f"*Правила профиля `{profile}` хранятся в SQLite "
                 "(data/vak_rules.db) и редактируются обычными SQL-запросами.*")
    lines.append("")
