"""
Convert Markdown reports to formatted DOCX files.
Formatting: Times New Roman 12, Headings TNR 14, 1.15 line spacing, justified.
"""
import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

def set_cell_shading(cell, color):
    shading = cell._element.get_or_add_tcPr()
    s = shading.makeelement(qn('w:shd'), {
        qn('w:val'): 'clear',
        qn('w:color'): 'auto',
        qn('w:fill'): color
    })
    shading.append(s)

def style_doc(doc):
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(12)
    style.paragraph_format.line_spacing = 1.15
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = 'Times New Roman'
        run.font.color.rgb = RGBColor(0, 0, 0)
        if level == 1:
            run.font.size = Pt(16)
        elif level == 2:
            run.font.size = Pt(14)
        else:
            run.font.size = Pt(13)
    return h

def add_para(doc, text, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = align
    p.paragraph_format.line_spacing = 1.15
    # Handle bold markers **text**
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = p.add_run(part[2:-2])
            run.bold = True
        else:
            run = p.add_run(part)
            run.bold = bold
        run.font.name = 'Times New Roman'
        run.font.size = Pt(size)
        run.italic = italic
    return p

def add_table_from_rows(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header row
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        set_cell_shading(cell, 'D9E2F3')
    # Data rows
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.name = 'Times New Roman'
            run.font.size = Pt(10)
    doc.add_paragraph()

def parse_md_table(lines, start_idx):
    """Parse a markdown table starting at start_idx. Returns (headers, rows, end_idx)."""
    headers = [c.strip() for c in lines[start_idx].strip().strip('|').split('|')]
    rows = []
    i = start_idx + 2  # skip separator
    while i < len(lines) and '|' in lines[i] and lines[i].strip().startswith('|'):
        row = [c.strip() for c in lines[i].strip().strip('|').split('|')]
        rows.append(row)
        i += 1
    return headers, rows, i

def convert_md_to_docx(md_path, docx_path, title):
    doc = Document()
    style_doc(doc)
    
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    i = 0
    in_code_block = False
    code_lines = []
    
    while i < len(lines):
        line = lines[i]
        
        # Code block
        if line.strip().startswith('```'):
            if in_code_block:
                # End code block - add as formatted paragraph
                code_text = '\n'.join(code_lines)
                p = doc.add_paragraph()
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                run = p.add_run(code_text)
                run.font.name = 'Courier New'
                run.font.size = Pt(9)
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
                code_lines = []
            i += 1
            continue
        
        if in_code_block:
            code_lines.append(line)
            i += 1
            continue
        
        stripped = line.strip()
        
        # Skip empty lines
        if not stripped:
            i += 1
            continue
        
        # Horizontal rule
        if stripped == '---':
            doc.add_paragraph('_' * 60)
            i += 1
            continue
        
        # Headings
        if stripped.startswith('# ') and not stripped.startswith('## '):
            add_heading_styled(doc, stripped[2:], level=1)
            i += 1
            continue
        if stripped.startswith('## '):
            add_heading_styled(doc, stripped[3:], level=2)
            i += 1
            continue
        if stripped.startswith('### '):
            add_heading_styled(doc, stripped[4:], level=3)
            i += 1
            continue
        
        # Table detection
        if '|' in stripped and stripped.startswith('|') and i + 1 < len(lines) and '---' in lines[i+1]:
            headers, rows, end_idx = parse_md_table(lines, i)
            add_table_from_rows(doc, headers, rows)
            i = end_idx
            continue
        
        # Numbered list
        if re.match(r'^\d+\.', stripped):
            text = re.sub(r'^\d+\.\s*', '', stripped)
            p = doc.add_paragraph(style='List Number')
            parts = re.split(r'(\*\*.*?\*\*)', text)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                else:
                    run = p.add_run(part)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(12)
            p.paragraph_format.line_spacing = 1.15
            i += 1
            continue
        
        # Bullet list
        if stripped.startswith('- ') or stripped.startswith('* '):
            text = stripped[2:]
            p = doc.add_paragraph(style='List Bullet')
            parts = re.split(r'(\*\*.*?\*\*)', text)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                else:
                    run = p.add_run(part)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(12)
            p.paragraph_format.line_spacing = 1.15
            i += 1
            continue
        
        # Block quote
        if stripped.startswith('> '):
            text = stripped[2:]
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.5)
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            run = p.add_run(text)
            run.italic = True
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)
            i += 1
            continue
        
        # Regular paragraph
        add_para(doc, stripped)
        i += 1
    
    doc.save(docx_path)
    print(f"[OK] Saved: {docx_path}")


if __name__ == '__main__':
    print("Converting Synopsis Report...")
    convert_md_to_docx(
        'Synopsis_Report_Final.md',
        'Synopsis_Report_AI_Sports_Platform.docx',
        'Project Synopsis — AI-Based Sports Platform'
    )
    
    print("Converting End-Term Report...")
    convert_md_to_docx(
        'EndTerm_Report_Final.md',
        'EndTerm_Report_AI_Sports_Platform.docx',
        'Project End-Term Report — AI-Based Sports Platform'
    )
    
    print("\nDone! Both reports converted to DOCX!")
