"""PDF/DOCX resume generation skill."""

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
RESUMES_DIR = BASE / "data" / "resumes"


def generate_pdf(resume_text: str, filename: str = "resume") -> str:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib.colors import HexColor

        RESUMES_DIR.mkdir(parents=True, exist_ok=True)
        pdf_path = RESUMES_DIR / f"{filename}.pdf"

        doc = SimpleDocTemplate(str(pdf_path), pagesize=letter,
                                topMargin=0.5*inch, bottomMargin=0.5*inch,
                                leftMargin=0.75*inch, rightMargin=0.75*inch)
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name='SectionHead', parent=styles['Heading2'],
                                   fontSize=11, spaceAfter=4, textColor=HexColor('#1a5276')))
        styles.add(ParagraphStyle(name='JobTitle', parent=styles['Normal'],
                                   fontSize=10, fontName='Helvetica-Bold'))
        styles.add(ParagraphStyle(name='JobDetail', parent=styles['Normal'],
                                   fontSize=9, textColor=HexColor('#555555')))
        try:
            styles.add(ParagraphStyle(name='BulletCustom', parent=styles['Normal'],
                                       fontSize=10, leftIndent=20, bulletIndent=10))
        except KeyError:
            pass

        story = []
        for line in resume_text.split("\n"):
            line = line.strip()
            if not line:
                story.append(Spacer(1, 4))
            elif line.startswith("# "):
                text = line[2:].strip()
                story.append(Spacer(1, 8))
                story.append(Paragraph(text.upper(), styles['SectionHead']))
                story.append(HRFlowable(width="100%", thickness=1, color=HexColor('#1a5276')))
            elif line.startswith("## "):
                text = line[3:].strip()
                story.append(Paragraph(text, styles['JobTitle']))
            elif line.startswith("- "):
                story.append(Paragraph(line, styles['BulletCustom']))
            else:
                story.append(Paragraph(line, styles['Normal']))

        doc.build(story)
        return str(pdf_path)
    except ImportError:
        txt_path = RESUMES_DIR / f"{filename}.txt"
        txt_path.write_text(resume_text, encoding="utf-8")
        return str(txt_path)


def generate_docx(resume_text: str, filename: str = "resume") -> str:
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        RESUMES_DIR.mkdir(parents=True, exist_ok=True)
        docx_path = RESUMES_DIR / f"{filename}.docx"

        doc = Document()
        style = doc.styles['Normal']
        style.font.name = 'Calibri'
        style.font.size = Pt(10)

        for line in resume_text.split("\n"):
            line = line.strip()
            if not line:
                doc.add_paragraph("")
            elif line.startswith("# "):
                p = doc.add_heading(line[2:].strip(), level=1)
                for run in p.runs:
                    run.font.color.rgb = RGBColor(0x1a, 0x52, 0x76)
            elif line.startswith("## "):
                doc.add_heading(line[3:].strip(), level=2)
            elif line.startswith("- "):
                doc.add_paragraph(line[2:], style='List Bullet')
            else:
                doc.add_paragraph(line)

        doc.save(str(docx_path))
        return str(docx_path)
    except ImportError:
        txt_path = RESUMES_DIR / f"{filename}.txt"
        txt_path.write_text(resume_text, encoding="utf-8")
        return str(txt_path)
