"""Форматирование готового .docx по правилам из SQLite-базы.

В отличие от :mod:`phdblender.md2docx` (конвертация Markdown в Word),
этот модуль берёт уже существующий документ, загружает его и приводит
его оформление к профилю правил: геометрия страницы, шрифты, кегль,
межстрочный интервал, абзацный отступ, выравнивание и отбивки стилей.
"""
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .md2docx import STYLE_NAMES
from .rules_db import get_flat_rules, get_styles

_ALIGN = {
    "LEFT": WD_ALIGN_PARAGRAPH.LEFT,
    "CENTER": WD_ALIGN_PARAGRAPH.CENTER,
    "RIGHT": WD_ALIGN_PARAGRAPH.RIGHT,
    "JUSTIFY": WD_ALIGN_PARAGRAPH.JUSTIFY,
}

DOCX_FILTER = "Документы Word (*.docx);;Все файлы (*)"


# ------------------------------------------------------------------ loading

def load_document(path):
    """Загрузить .docx документ (используется и панелью UI)."""
    return Document(str(path))


def describe_document(path):
    """Краткое описание документа для предпросмотра в UI."""
    doc = load_document(path)
    section = doc.sections[0]
    styles = sorted({p.style.name for p in doc.paragraphs if p.text.strip()})
    return {
        "paragraphs": len(doc.paragraphs),
        "tables": len(doc.tables),
        "sections": len(doc.sections),
        "page": {
            "width_cm": round(section.page_width.cm, 2),
            "height_cm": round(section.page_height.cm, 2),
            "margin_left_cm": round(section.left_margin.cm, 2),
            "margin_right_cm": round(section.right_margin.cm, 2),
            "margin_top_cm": round(section.top_margin.cm, 2),
            "margin_bottom_cm": round(section.bottom_margin.cm, 2),
        },
        "styles": styles,
    }


def document_preview(path, max_paragraphs=300):
    """Список строк «стиль | текст» для предпросмотра содержимого."""
    doc = load_document(path)
    lines = []
    for paragraph in doc.paragraphs[:max_paragraphs]:
        text = paragraph.text.strip()
        if text:
            lines.append((paragraph.style.name, text))
    return lines


# --------------------------------------------------------------- formatting

def _apply_page_setup(doc, rules):
    section = doc.sections[0]
    for attribute, key, default in (
            ("page_width", "page_width_cm", 21.0),
            ("page_height", "page_height_cm", 29.7),
            ("left_margin", "margin_left_cm", 3.0),
            ("right_margin", "margin_right_cm", 2.0),
            ("top_margin", "margin_top_cm", 2.0),
            ("bottom_margin", "margin_bottom_cm", 2.0),
    ):
        value = Cm(float(rules.get(key, default)))
        setattr(section, attribute, value)


def _set_font(style, font_name, size_pt, bold, italic):
    font = style.font
    font.name = font_name
    font.size = Pt(size_pt)
    font.bold = bool(bold)
    font.italic = bool(italic)
    font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font_name)


def _apply_style_spec(doc, style_name, spec, defaults):
    """Создать/обновить один стиль шаблона по спецификации из SQLite."""
    font_name = spec.get("font") or defaults["font_name"]
    size_pt = float(spec.get("size_pt") or defaults["font_size"])
    if style_name in doc.styles:
        style = doc.styles[style_name]
    else:
        style = doc.styles.add_style(style_name, WD_STYLE_TYPE.PARAGRAPH)
        try:
            style.base_style = doc.styles["Normal"]
        except KeyError:
            pass
    _set_font(style, font_name, size_pt, spec.get("bold") or 0,
              spec.get("italic") or 0)
    pf = style.paragraph_format
    pf.alignment = _ALIGN.get(
        (spec.get("alignment") or "LEFT").upper(), WD_ALIGN_PARAGRAPH.LEFT)
    if spec.get("first_line_cm") is not None:
        pf.first_line_indent = Cm(float(spec["first_line_cm"]))
    else:
        pf.first_line_indent = None
    pf.space_after = Pt(float(spec.get("space_after_pt") or 0))
    pf.line_spacing = defaults["line_spacing"]


def format_document(path, conn, profile="template", out_path=None):
    """Переформатировать .docx по профилю правил.

    Возвращает ``(out_path, report)``, где report — список строк с
    описанием применённых изменений.
    """
    path = Path(path)
    rules = get_flat_rules(conn, profile)
    style_specs = get_styles(conn, profile)
    defaults = {
        "font_name": rules.get("font_name", "Times New Roman"),
        "font_size": float(rules.get("font_size_pt", 14)),
        "line_spacing": float(rules.get("line_spacing", 1.0)),
        "first_line": float(rules.get("first_line_indent_cm", 1.25)),
    }

    doc = load_document(path)

    _apply_page_setup(doc, rules)
    report = [
        (f"Геометрия страницы: {rules.get('page_width_cm', 21.0)}×"
         f"{rules.get('page_height_cm', 29.7)} см, поля "
         f"{rules.get('margin_left_cm', 3.0)}/"
         f"{rules.get('margin_right_cm', 2.0)}/"
         f"{rules.get('margin_top_cm', 2.0)}/"
         f"{rules.get('margin_bottom_cm', 2.0)} см"),
        (f"Шрифт основного текста: {defaults['font_name']} "
         f"{defaults['font_size']} пт, интервал {defaults['line_spacing']}"),
    ]

    normal = doc.styles["Normal"]
    _set_font(normal, defaults["font_name"], defaults["font_size"], False, False)
    normal.paragraph_format.line_spacing = defaults["line_spacing"]
    normal.paragraph_format.first_line_indent = Cm(defaults["first_line"])
    normal.paragraph_format.space_after = Pt(0)

    for name, spec in style_specs.items():
        _apply_style_spec(doc, name, spec, defaults)
    report.append(f"Обновлено стилей шаблона: {len(style_specs)}")

    known = set(style_specs) | set(STYLE_NAMES.values()) | {"Normal"}
    reformatted = 0
    for paragraph in doc.paragraphs:
        if paragraph.style.name not in known:
            continue
        spec = style_specs.get(paragraph.style.name)
        pf = paragraph.paragraph_format
        if spec is not None:
            if spec.get("alignment"):
                pf.alignment = _ALIGN.get(spec["alignment"].upper(),
                                          WD_ALIGN_PARAGRAPH.LEFT)
            if spec.get("first_line_cm") is not None:
                pf.first_line_indent = Cm(float(spec["first_line_cm"]))
            pf.space_after = Pt(float(spec.get("space_after_pt") or 0))
        else:
            # Обычные абзацы: применяем правила основного текста.
            pf.first_line_indent = Cm(defaults["first_line"])
            pf.space_after = Pt(0)
            pf.line_spacing = defaults["line_spacing"]
        reformatted += 1
    report.append(f"Переоформлено абзацев: {reformatted}")

    if out_path is None:
        out_path = path.with_name(f"{path.stem}_formatted{path.suffix}")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    report.append(f"Результат сохранён: {out_path}")
    return out_path, report


def format_report_text(path, report):
    """Текст отчёта для показа в UI и сохранения рядом с документом."""
    lines = [f"Отчёт о форматировании: {path}"]
    lines.extend(f"  • {item}" for item in report)
    return "\n".join(lines)
