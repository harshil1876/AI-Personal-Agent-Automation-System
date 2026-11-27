from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

root = Path(__file__).resolve().parent.parent
source = root / 'docs' / 'ANTIGRAVITY_HANDOFF.md'
output = root / 'Personal Agent - Antigravity Handoff.docx'
lines = source.read_text(encoding='utf-8').splitlines()
doc = Document()
section = doc.sections[0]
section.top_margin = Inches(0.7)
section.bottom_margin = Inches(0.7)
section.left_margin = Inches(0.8)
section.right_margin = Inches(0.8)
styles = doc.styles
styles['Normal'].font.name = 'Aptos'
styles['Normal'].font.size = Pt(10.5)
for name, size, color in [('Title', 24, '000000'), ('Heading 1', 16, '000000'), ('Heading 2', 13, '1F4E79'), ('Heading 3', 11, '000000')]:
    style = styles[name]
    style.font.name = 'Aptos'
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)

def shade(cell, fill):
    props = cell._tc.get_or_add_tcPr()
    element = OxmlElement('w:shd')
    element.set(qn('w:fill'), fill)
    props.append(element)

def add_table(rows):
    headers = [x.strip() for x in rows[0].strip('|').split('|')]
    data = [[x.strip() for x in row.strip('|').split('|')] for row in rows[2:]]
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, value in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = value
        shade(cell, '1F4E79')
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
    for row_index, row in enumerate(data):
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value
            if row_index % 2:
                shade(cells[i], 'EEF3F8')
    doc.add_paragraph()

i = 0
in_code = False
code_lines = []
while i < len(lines):
    line = lines[i]
    if line.startswith('```'):
        if in_code:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            run = p.add_run('\n'.join(code_lines))
            run.font.name = 'Consolas'
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor.from_string('333333')
            code_lines = []
            in_code = False
        else:
            in_code = True
        i += 1
        continue
    if in_code:
        code_lines.append(line)
        i += 1
        continue
    if not line.strip():
        i += 1
        continue
    if line.startswith('|') and i + 1 < len(lines) and lines[i + 1].startswith('| ---'):
        rows = [line, lines[i + 1]]
        i += 2
        while i < len(lines) and lines[i].startswith('|'):
            rows.append(lines[i])
            i += 1
        add_table(rows)
        continue
    if line.startswith('# '):
        p = doc.add_paragraph(style='Title')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(line[2:])
    elif line.startswith('## '):
        doc.add_heading(line[3:], level=1)
    elif line.startswith('### '):
        doc.add_heading(line[4:], level=2)
    elif line.startswith('- '):
        doc.add_paragraph(line[2:], style='List Bullet')
    elif line.startswith('> '):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        run = p.add_run(line[2:])
        run.italic = True
    else:
        doc.add_paragraph(line)
    i += 1

doc.save(output)
print(output)
