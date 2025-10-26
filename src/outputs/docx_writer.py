from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
import os


def save_docx(content: str, filepath: str) -> None:
    """
    Save AI-generated content into a DOCX file with support for
    text formatting, images, and tables.
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    doc = Document()

    # Title
    title = doc.add_heading("AI Generated Document", level=0)
    title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

    # Default style
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    for para in content.split("\n\n"):
        if "[IMAGE]" in para:
            try:
                placeholder = "assets/placeholder.png"
                if os.path.exists(placeholder):
                    doc.add_picture(placeholder, width=Inches(3))
                else:
                    doc.add_paragraph("📷 [Placeholder for Image]")
            except Exception:
                doc.add_paragraph("📷 [Placeholder for Image]")

        elif "[TABLE]" in para:
            table = doc.add_table(rows=2, cols=2)
            table.style = "Light List Accent 1"
            table.cell(0, 0).text = "Key"
            table.cell(0, 1).text = "Value"
            table.cell(1, 0).text = "Example 1"
            table.cell(1, 1).text = "Example Value"

        elif para.strip():
            p = doc.add_paragraph(para.strip())
            p.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
            if p.runs:
                run = p.runs[0]
                run.font.size = Pt(11)

    doc.save(filepath)
