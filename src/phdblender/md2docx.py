"""Markdown -> Word (.docx) converter driven by the SQLite rule base.

The converter maps the structural elements of the article drafts
(headings, paragraphs, figures with captions, tables, formulas, lists,
references) onto the paragraph styles of the VAK template and applies the
page geometry stored in the rule base.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .latexlite import latex_to_text
from .rules_db import get_flat_rules, get_styles

_ALIGN = {
    "LEFT": WD_ALIGN_PARAGRAPH.LEFT,
    "CENTER": WD_ALIGN_PARAGRAPH.CENTER,
    "RIGHT": WD_ALIGN_PARAGRAPH.RIGHT,
    "JUSTIFY": WD_ALIGN_PARAGRAPH.JUSTIFY,
}

# Sections that must keep the unnumbered heading style.
UNNUMBERED = {"список литературы", "references", "что требуется перед подачей"}

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")
_IMAGE_RE = re.compile(r"^!\[(.*?)\]\((.+?)\)\s*$")
_LIST_ITEM_RE = re.compile(r"^(\s*)([-*]|\d+[.)])\s+(.*)$")
_QUOTE_RE = re.compile(r"^>\s?(.*)$")
_HR_RE = re.compile(r"^-{3,}\s*$")
_BOLD_LINE_RE = re.compile(r"^\*\*(.+)\*\*$", re.DOTALL)
_TABLE_SEPARATOR_RE = re.compile(r"^\|?[\s:|-]+\|?\s*$")
_INLINE_RE = re.compile(
    r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+`|\[[^\]]+\]\([^)]+\))", re.DOTALL)
_TABLE_SPLIT_RE = re.compile(r"\s*\|\s*")
_MATH_SPAN_RE = re.compile(r"\\\[([^\]]*?)\\\]|\\\((.*?)\\\)", re.DOTALL)

STYLE_NAMES = {
    "title": "$_Статья_название",
    "section": "$_Раздел_название_с_номером",
    "section_unnumbered": "$_Раздел_название_без_номера",
    "body": "$_Абзац_(обычный)",
    "bullet": "$_Абзац_с_маркером",
    "quote": "$_Аннотация",
    "figure": "$_Рисунок",
    "figure_caption": "$_Рисунок_название_с_номером",
    "figure_note": "$_Рисунок_пояснение",
    "table_caption": "$_Таблица_название",
    "table_content": "$_Таблица_содержимое",
    "formula": "$_Формула",
    "references": "$_Список_литературы",
}


# ---------------------------------------------------------------- documents

def _setup_page(doc, rules):
    section = doc.sections[0]
    section.page_width = Cm(float(rules.get("page_width_cm", 21.0)))
    section.page_height = Cm(float(rules.get("page_height_cm", 29.7)))
    section.left_margin = Cm(float(rules.get("margin_left_cm", 3.0)))
    section.right_margin = Cm(float(rules.get("margin_right_cm", 2.0)))
    section.top_margin = Cm(float(rules.get("margin_top_cm", 2.0)))
    section.bottom_margin = Cm(float(rules.get("margin_bottom_cm", 2.0)))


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


def _ensure_styles(doc, rules, style_specs):
    """Create the template paragraph styles in the output document."""
    font_name = rules.get("font_name", "Times New Roman")
    font_size = float(rules.get("font_size_pt", 14))
    line_spacing = float(rules.get("line_spacing", 1.0))
    first_line = float(rules.get("first_line_indent_cm", 1.25))

    normal = doc.styles["Normal"]
    _set_font(normal, font_name, font_size, False, False)
    normal.paragraph_format.line_spacing = line_spacing
    normal.paragraph_format.first_line_indent = Cm(first_line)
    normal.paragraph_format.space_after = Pt(0)

    for name, spec in style_specs.items():
        if name in doc.styles:
            style = doc.styles[name]
        else:
            style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = doc.styles["Normal"]
        _set_font(
            style,
            spec.get("font") or font_name,
            spec.get("size_pt") or font_size,
            spec.get("bold") or 0,
            spec.get("italic") or 0,
        )
        pf = style.paragraph_format
        pf.alignment = _ALIGN.get((spec.get("alignment") or "LEFT").upper(),
                                  WD_ALIGN_PARAGRAPH.LEFT)
        if spec.get("first_line_cm") is not None:
            pf.first_line_indent = Cm(float(spec["first_line_cm"]))
        else:
            pf.first_line_indent = None
        pf.space_after = Pt(float(spec.get("space_after_pt") or 0))
        pf.line_spacing = line_spacing


# ------------------------------------------------------------------ parser

def parse_blocks(md_text):
    """Parse the draft Markdown into a flat list of (kind, data) blocks."""
    lines = md_text.splitlines()
    blocks = []
    paragraph = []

    def flush():
        if paragraph:
            blocks.append(("paragraph", "\n".join(paragraph)))
            paragraph.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush()
            i += 1
            continue

        match = _HEADING_RE.match(stripped)
        if match:
            flush()
            blocks.append(("heading", (len(match.group(1)), match.group(2).strip())))
            i += 1
            continue

        if _HR_RE.match(stripped) and not paragraph:
            flush()
            blocks.append(("hr", None))
            i += 1
            continue

        image = _IMAGE_RE.match(stripped)
        if image:
            flush()
            blocks.append(("image", (image.group(1), image.group(2))))
            i += 1
            continue

        if stripped.startswith(("\\[", "\\(")):
            formula = [stripped]
            closer = "\\]" if stripped.startswith("\\[") else "\\)"
            while closer not in lines[i]:
                i += 1
                if i >= len(lines):
                    break
                formula.append(lines[i].strip())
            blocks.append(("formula", " ".join(formula)))
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) \
                and _TABLE_SEPARATOR_RE.match(lines[i + 1].strip()):
            flush()
            header = _split_table_row(stripped)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_split_table_row(lines[i].strip()))
                i += 1
            blocks.append(("table", (header, rows)))
            continue

        list_item = _LIST_ITEM_RE.match(line)
        if list_item:
            flush()
            marker = list_item.group(2)
            text = list_item.group(3)
            while i + 1 < len(lines):
                nxt = lines[i + 1].strip()
                if not nxt or _HEADING_RE.match(nxt) or _IMAGE_RE.match(nxt) \
                        or nxt.startswith(("|", "\\[", "\\(", ">")) \
                        or _LIST_ITEM_RE.match(lines[i + 1]):
                    break
                text += " " + nxt
                i += 1
            blocks.append(("list_item", (marker not in ("-", "*"), marker, text)))
            i += 1
            continue

        quote = _QUOTE_RE.match(line)
        if quote:
            flush()
            blocks.append(("quote", quote.group(1)))
            i += 1
            continue

        paragraph.append(stripped)
        i += 1

    flush()
    return blocks


def _split_table_row(row):
    row = row.strip()
    row = row.removeprefix("|")
    row = row.removesuffix("|")
    return [cell.strip() for cell in _TABLE_SPLIT_RE.split(row)]


# ----------------------------------------------------------------- renderer

def _render_math_spans(text):
    """Replace inline \\[...\\] and \\(...\\) spans with Unicode math."""
    def repl(match):
        source = match.group(1) if match.group(1) is not None else match.group(2)
        return latex_to_text(source)
    return _MATH_SPAN_RE.sub(repl, text)


def _add_runs(paragraph, text, rules):
    """Render inline Markdown (bold, italic, code, links, math) into runs."""
    text = _render_math_spans(text)
    for chunk in _INLINE_RE.split(text):
        if not chunk:
            continue
        if chunk.startswith("**") and chunk.endswith("**") and len(chunk) > 4:
            run = paragraph.add_run(chunk[2:-2])
            run.bold = True
        elif chunk.startswith("`") and chunk.endswith("`") and len(chunk) > 2:
            run = paragraph.add_run(chunk[1:-1])
            listing_font = rules.get("listing_font", "Courier New")
            run.font.name = listing_font
            rpr = run._element.get_or_add_rPr()
            rfonts = rpr.get_or_add_rFonts()
            for attr in ("w:ascii", "w:hAnsi", "w:cs"):
                rfonts.set(qn(attr), listing_font)
        elif chunk.startswith("*") and chunk.endswith("*") and len(chunk) > 2:
            run = paragraph.add_run(chunk[1:-1])
            run.italic = True
        elif chunk.startswith("["):
            match = re.match(r"\[([^\]]+)\]\(([^)]+)\)", chunk)
            if match:
                _add_hyperlink(paragraph, match.group(1), match.group(2))
            else:
                paragraph.add_run(chunk)
        else:
            paragraph.add_run(chunk)


def _add_hyperlink(paragraph, text, url):
    r_id = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True)
    hyperlink = paragraph._element.makeelement(qn("w:hyperlink"), {qn("r:id"): r_id})
    new_run = paragraph._element.makeelement(qn("w:r"), {})
    r_pr = paragraph._element.makeelement(qn("w:rPr"), {})
    style_el = paragraph._element.makeelement(qn("w:rStyle"), {})
    style_el.set(qn("w:val"), "Hyperlink")
    r_pr.append(style_el)
    new_run.append(r_pr)
    text_el = paragraph._element.makeelement(qn("w:t"), {})
    text_el.text = text
    new_run.append(text_el)
    hyperlink.append(new_run)
    paragraph._element.append(hyperlink)


def check_figures(md_text, base_dir=None):
    """Verify image references in a Markdown document.

    Returns a list of ``(alt, reference, exists, resolved_path)`` so the UI
    can highlight and report broken pictures before conversion to Word.
    """
    results = []
    pattern = re.compile(r"^!\[(.*?)\]\((.+?)\)\s*$", re.MULTILINE)
    for alt, path in pattern.findall(md_text):
        image = Path(path)
        if not image.is_absolute() and base_dir is not None:
            image = Path(base_dir) / image
        results.append((alt, path, image.exists(), image))
    return results


def convert_markdown(md_text, out_path, conn, profile="template",
                     number_sections=True, base_dir=None):
    """Convert article Markdown to .docx applying the rule base."""
    rules = get_flat_rules(conn, profile)
    style_specs = get_styles(conn, profile)
    if not rules.get("listing_font"):
        rules["listing_font"] = "Courier New"

    doc = Document()
    _setup_page(doc, rules)
    _ensure_styles(doc, rules, style_specs)

    blocks = parse_blocks(md_text)
    figure_width = Cm(float(rules.get("figure_max_width_cm", 11)))
    table_width = float(rules.get("table_max_width_cm", 11))

    section_counter = 0
    in_references = False

    for index, (kind, data) in enumerate(blocks):
        if kind == "heading":
            level, text = data
            is_unnumbered = text.strip().lower() in UNNUMBERED
            if level == 1:
                paragraph = doc.add_paragraph(style=STYLE_NAMES["title"])
                _add_runs(paragraph, text, rules)
            else:
                numbered = number_sections and not is_unnumbered
                style_name = STYLE_NAMES["section"] if numbered \
                    else STYLE_NAMES["section_unnumbered"]
                paragraph = doc.add_paragraph(style=style_name)
                if numbered and level == 2:
                    section_counter += 1
                    paragraph.add_run(f"{section_counter}. ")
                _add_runs(paragraph, text, rules)
            in_references = is_unnumbered
        elif kind == "paragraph":
            _render_paragraph(doc, data, rules, blocks, index)
        elif kind == "image":
            next_is_caption = index + 1 < len(blocks) and blocks[index + 1][0] == "paragraph" \
                and _BOLD_LINE_RE.match(blocks[index + 1][1])
            _add_image(doc, data, figure_width, base_dir,
                       add_caption=not next_is_caption)
        elif kind == "table":
            _add_table(doc, data, rules, table_width)
        elif kind == "formula":
            paragraph = doc.add_paragraph(style=STYLE_NAMES["formula"])
            paragraph.add_run(latex_to_text(data))
        elif kind == "list_item":
            ordered, marker, text = data
            style_name = STYLE_NAMES["references"] if in_references \
                else STYLE_NAMES["body"]
            paragraph = doc.add_paragraph(style=style_name)
            if ordered:
                _add_runs(paragraph, marker + " " + text, rules)
            else:
                paragraph.paragraph_format.left_indent = Cm(0.75)
                paragraph.add_run("\u2013 ")
                _add_runs(paragraph, text, rules)
        elif kind == "quote":
            paragraph = doc.add_paragraph(style=STYLE_NAMES["quote"])
            _add_runs(paragraph, data, rules)
        elif kind == "hr":
            continue

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


def _render_paragraph(doc, data, rules, blocks, index):
    bold_line = _BOLD_LINE_RE.match(data)
    if bold_line:
        content = bold_line.group(1).strip()
        if re.match(r"^(Рисунок|Figure)\b", content):
            paragraph = doc.add_paragraph(style=STYLE_NAMES["figure_caption"])
        elif re.match(r"^(Таблица|Табл|Table)\b", content):
            paragraph = doc.add_paragraph(style=STYLE_NAMES["table_caption"])
        else:
            paragraph = doc.add_paragraph(style=STYLE_NAMES["body"])
        _add_runs(paragraph, content, rules)
    else:
        paragraph = doc.add_paragraph(style=STYLE_NAMES["body"])
        _add_runs(paragraph, data, rules)


def _add_image(doc, data, width, base_dir, add_caption=True):
    alt, path = data
    paragraph = doc.add_paragraph(style=STYLE_NAMES["figure"])
    run = paragraph.add_run()
    image = Path(path)
    if not image.is_absolute() and base_dir is not None:
        image = Path(base_dir) / image
    if image.exists():
        run.add_picture(str(image), width=width)
    else:
        paragraph.add_run(f"[рисунок не найден: {path}]")
    if alt and add_caption:
        caption = doc.add_paragraph(style=STYLE_NAMES["figure_caption"])
        caption.add_run(alt)


def _add_table(doc, data, rules, table_width):
    header, rows = data
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.style = "Table Grid"

    def fill(cells, values, bold=False):
        for cell, value in zip(cells, values):
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.style = doc.styles[STYLE_NAMES["table_content"]]
            if bold:
                paragraph.add_run(value).bold = True
            else:
                _add_runs(paragraph, value, rules)

    fill(table.rows[0].cells, header, bold=True)
    for row, values in zip(table.rows[1:], rows):
        fill(row.cells, values)

    table.autofit = True
    doc.add_paragraph(style=doc.styles[STYLE_NAMES["table_content"]])
