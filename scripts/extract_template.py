"""Extract structure, styles and page setup from the VAK template docx."""
import json

from docx import Document

doc = Document('data/VAKrules/TemplateFCSVSU.docx')

out = []
out.append('=== PARAGRAPHS ===')
used_paragraphs = [p for p in doc.paragraphs if p.text.strip()]
for i, p in enumerate(used_paragraphs):
    t = p.text.strip()
    runs = []
    for r in p.runs[:3]:
        f = r.font
        runs.append({
            'bold': f.bold, 'italic': f.italic, 'size': str(f.size),
            'name': f.name, 'caps': f.all_caps,
        })
    out.append(f'{i:3d} [{p.style.name}] align={p.alignment} {t[:200]}')
    for r in runs:
        out.append(f'      run: {r}')

out.append('')
out.append('=== STYLES USED ===')
out.extend(sorted({p.style.name for p in doc.paragraphs}))

out.append('')
out.append('=== STYLE DEFINITIONS ===')
for s in doc.styles:
    try:
        if s.type is not None and s.font is not None:
            f = s.font
            pf = getattr(s, 'paragraph_format', None)
            info = {
                'name': s.name,
                'font': f.name,
                'size': str(f.size),
                'bold': f.bold,
                'italic': f.italic,
                'first_line_indent': str(pf.first_line_indent) if pf else None,
                'space_after': str(pf.space_after) if pf else None,
                'alignment': str(pf.alignment) if pf else None,
            }
            out.append(json.dumps(info, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001 - report any style-reading problem
        out.append(f'style error: {e}')

out.append('')
out.append('=== SECTIONS (page setup) ===')
for si, sec in enumerate(doc.sections):
    out.append(json.dumps({
        'section': si,
        'page_width_cm': sec.page_width.cm,
        'page_height_cm': sec.page_height.cm,
        'left_cm': sec.left_margin.cm,
        'right_cm': sec.right_margin.cm,
        'top_cm': sec.top_margin.cm,
        'bottom_cm': sec.bottom_margin.cm,
    }))

out.append('')
out.append('=== TABLES ===')
for ti, tb in enumerate(doc.tables):
    out.append(f'--- table {ti}: rows={len(tb.rows)} cols={len(tb.columns)}')
    for r in tb.rows[:4]:
        cells = [c.text.strip()[:40] for c in r.cells]
        out.append('   | ' + ' | '.join(cells))

with open('data/VAKrules/template_dump.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('done', len(out))
