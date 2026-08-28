"""Convert EndTerm_Report_Final.md to DOCX with diagram images embedded inline."""
import re, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

IMG_DIR = os.path.dirname(os.path.abspath(__file__))

# Map: if a code block appears after this heading text, replace with this image
DIAGRAM_MAP = {
    '8.1 System Architecture': ('system_architecture.png', 'Fig. 1: System Architecture Diagram'),
    '8.3 Activity Diagram': ('activity_diagram.png', 'Fig. 3: Activity Diagram - Video Upload & AI Analysis'),
}

# Images to insert AFTER specific headings (no code block replacement needed)
INSERT_AFTER = {
    '8.2 Use Case Diagram': ('use_case_diagram.png', 'Fig. 2: Use Case Diagram'),
}

def shade(cell, color):
    tc = cell._element.get_or_add_tcPr()
    s = tc.makeelement(qn('w:shd'), {qn('w:val'):'clear',qn('w:color'):'auto',qn('w:fill'):color})
    tc.append(s)

def parse_md_table(lines, idx):
    headers = [c.strip() for c in lines[idx].strip().strip('|').split('|')]
    rows = []
    i = idx + 2
    while i < len(lines) and '|' in lines[i] and lines[i].strip().startswith('|'):
        rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
        i += 1
    return headers, rows, i

def convert():
    doc = Document()
    # Style
    st = doc.styles['Normal']
    st.font.name = 'Times New Roman'
    st.font.size = Pt(12)
    st.paragraph_format.line_spacing = 1.15
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    with open('EndTerm_Report_Final.md', 'r', encoding='utf-8') as f:
        lines = f.read().split('\n')

    i = 0
    in_code = False
    code_lines = []
    last_heading = ''
    skip_code_block = False

    while i < len(lines):
        line = lines[i]

        # Code block toggle
        if line.strip().startswith('```'):
            if in_code:
                # End code block
                if skip_code_block:
                    skip_code_block = False
                else:
                    txt = '\n'.join(code_lines)
                    p = doc.add_paragraph()
                    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    r = p.add_run(txt)
                    r.font.name = 'Courier New'
                    r.font.size = Pt(9)
                code_lines = []
                in_code = False
            else:
                in_code = True
                code_lines = []
                # Check if this code block should be replaced with an image
                skip_code_block = False
                for key, (img, cap) in DIAGRAM_MAP.items():
                    if key in last_heading:
                        img_path = os.path.join(IMG_DIR, img)
                        if os.path.exists(img_path):
                            doc.add_picture(img_path, width=Inches(5.5))
                            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                            cp = doc.add_paragraph()
                            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            cr = cp.add_run(cap)
                            cr.font.name = 'Times New Roman'
                            cr.font.size = Pt(11)
                            cr.italic = True
                            doc.add_paragraph()
                            skip_code_block = True
                            print(f"  Replaced code block with {img}")
                        break
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        if stripped == '---':
            doc.add_paragraph('_' * 60)
            i += 1
            continue

        # Headings
        if stripped.startswith('# ') and not stripped.startswith('## '):
            h = doc.add_heading(stripped[2:], level=1)
            for r in h.runs: r.font.name='Times New Roman'; r.font.color.rgb=RGBColor(0,0,0); r.font.size=Pt(16)
            last_heading = stripped[2:]
            i += 1
            continue
        if stripped.startswith('## '):
            h = doc.add_heading(stripped[3:], level=2)
            for r in h.runs: r.font.name='Times New Roman'; r.font.color.rgb=RGBColor(0,0,0); r.font.size=Pt(14)
            last_heading = stripped[3:]
            # Check if we need to insert an image after this heading
            for key, (img, cap) in INSERT_AFTER.items():
                if key in last_heading:
                    img_path = os.path.join(IMG_DIR, img)
                    if os.path.exists(img_path):
                        # We'll insert after the content following this heading
                        pass
            i += 1
            continue
        if stripped.startswith('### '):
            h = doc.add_heading(stripped[4:], level=3)
            for r in h.runs: r.font.name='Times New Roman'; r.font.color.rgb=RGBColor(0,0,0); r.font.size=Pt(13)
            last_heading = stripped[4:]
            i += 1
            continue

        # Table
        if '|' in stripped and stripped.startswith('|') and i+1 < len(lines) and '---' in lines[i+1]:
            headers, rows, end = parse_md_table(lines, i)
            t = doc.add_table(rows=1+len(rows), cols=len(headers))
            t.style = 'Table Grid'
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for ci, hd in enumerate(headers):
                cell = t.rows[0].cells[ci]; cell.text=''
                r = cell.paragraphs[0].add_run(hd); r.bold=True; r.font.name='Times New Roman'; r.font.size=Pt(10)
                shade(cell, 'D9E2F3')
            for ri, row in enumerate(rows):
                for ci, val in enumerate(row):
                    cell = t.rows[ri+1].cells[ci]; cell.text=''
                    r = cell.paragraphs[0].add_run(val); r.font.name='Times New Roman'; r.font.size=Pt(10)
            doc.add_paragraph()
            i = end
            continue

        # Numbered list
        if re.match(r'^\d+\.', stripped):
            text = re.sub(r'^\d+\.\s*', '', stripped)
            p = doc.add_paragraph(style='List Number')
            for part in re.split(r'(\*\*.*?\*\*)', text):
                if part.startswith('**') and part.endswith('**'):
                    r = p.add_run(part[2:-2]); r.bold=True
                else:
                    r = p.add_run(part)
                r.font.name='Times New Roman'; r.font.size=Pt(12)
            p.paragraph_format.line_spacing = 1.15
            i += 1
            continue

        # Bullet
        if stripped.startswith('- ') or stripped.startswith('* '):
            text = stripped[2:]
            p = doc.add_paragraph(style='List Bullet')
            for part in re.split(r'(\*\*.*?\*\*)', text):
                if part.startswith('**') and part.endswith('**'):
                    r = p.add_run(part[2:-2]); r.bold=True
                else:
                    r = p.add_run(part)
                r.font.name='Times New Roman'; r.font.size=Pt(12)
            p.paragraph_format.line_spacing = 1.15
            i += 1
            continue

        # Blockquote
        if stripped.startswith('> '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.5)
            r = p.add_run(stripped[2:]); r.italic=True; r.font.name='Times New Roman'; r.font.size=Pt(12)
            i += 1
            continue

        # Normal paragraph
        p = doc.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.15
        for part in re.split(r'(\*\*.*?\*\*)', stripped):
            if part.startswith('**') and part.endswith('**'):
                r = p.add_run(part[2:-2]); r.bold=True
            else:
                r = p.add_run(part)
            r.font.name='Times New Roman'; r.font.size=Pt(12)
        i += 1

    # Now add ALL diagrams as an appendix section at the end
    h = doc.add_heading('APPENDIX: PROJECT DIAGRAMS', level=1)
    for r in h.runs: r.font.name='Times New Roman'; r.font.color.rgb=RGBColor(0,0,0)

    all_diagrams = [
        ('system_architecture.png', 'Fig. 1: System Architecture Diagram'),
        ('use_case_diagram.png', 'Fig. 2: Use Case Diagram'),
        ('activity_diagram.png', 'Fig. 3: Activity Diagram - Video Upload & AI Analysis'),
        ('er_diagram.png', 'Fig. 4: Entity Relationship Diagram'),
        ('ai_pipeline_diagram.png', 'Fig. 5: AI Analysis Pipeline'),
        ('class_diagram.png', 'Fig. 6: Module/Class Diagram'),
        ('ml_training_flow.png', 'Fig. 7: ML Model Training Pipeline'),
        ('feature_engineering.png', 'Fig. 8: Feature Engineering - 30 Features'),
    ]

    for img, cap in all_diagrams:
        path = os.path.join(IMG_DIR, img)
        if not os.path.exists(path):
            print(f"  SKIP: {img} not found")
            continue
        doc.add_picture(path, width=Inches(5.5))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cr = cp.add_run(cap)
        cr.font.name='Times New Roman'; cr.font.size=Pt(11); cr.italic=True
        doc.add_paragraph()
        print(f"  Added: {cap}")

    out = 'EndTerm_Report_AI_Sports_Platform.docx'
    doc.save(out)
    print(f"\nSaved: {out}")

if __name__ == '__main__':
    convert()
