"""Add diagram images to the End-Term Report DOCX."""
import os
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

REPORT = 'EndTerm_Report_AI_Sports_Platform.docx'
IMG_DIR = os.path.dirname(os.path.abspath(__file__))

DIAGRAMS = {
    'system_architecture.png': 'Fig. 1: System Architecture Diagram',
    'use_case_diagram.png': 'Fig. 2: Use Case Diagram',
    'activity_diagram.png': 'Fig. 3: Activity Diagram - Video Upload & AI Analysis',
    'er_diagram.png': 'Fig. 4: Entity Relationship Diagram (MongoDB Collections)',
    'ai_pipeline_diagram.png': 'Fig. 5: AI Analysis Pipeline - Data Flow Diagram',
    'class_diagram.png': 'Fig. 6: Module/Class Diagram - Backend Architecture',
}

doc = Document(REPORT)

# Find the Design chapter heading and add diagrams after it
for i, para in enumerate(doc.paragraphs):
    if 'CHAPTER 8' in para.text and 'DESIGN' in para.text.upper():
        # We'll add diagrams at end of document in a new section
        break

# Add a diagrams section at end
h = doc.add_heading('APPENDIX: PROJECT DIAGRAMS', level=1)
for run in h.runs:
    run.font.name = 'Times New Roman'

for img_file, caption in DIAGRAMS.items():
    img_path = os.path.join(IMG_DIR, img_file)
    if not os.path.exists(img_path):
        print(f"SKIP: {img_file} not found")
        continue
    
    # Add image
    doc.add_picture(img_path, width=Inches(5.5))
    last_para = doc.paragraphs[-1]
    last_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Add caption
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(11)
    run.italic = True
    
    doc.add_paragraph()  # spacing
    print(f"Added: {caption}")

doc.save(REPORT)
print(f"\nDone! Diagrams added to {REPORT}")
