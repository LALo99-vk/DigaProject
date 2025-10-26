from fpdf import FPDF
import os


class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
        self.set_margins(20, 20, 20)

    def header(self):
        self.set_font("Arial", style="B", size=14)
        self.cell(0, 10, "AI Generated Document", ln=True, align="C")
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", size=8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def save_pdf(content: str, filepath: str) -> None:
    """
    Save AI-generated content into a styled PDF with placeholders.
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    pdf = PDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    for para in content.split("\n\n"):
        para = para.strip()
        if not para:
            continue

        if "[IMAGE]" in para:
            pdf.set_font("Arial", style="I", size=11)
            pdf.multi_cell(0, 8, "📷 [Placeholder for Image]")
            pdf.ln(3)

        elif "[TABLE]" in para:
            pdf.set_font("Arial", style="I", size=11)
            pdf.multi_cell(0, 8, "📊 [Table Placeholder]")
            pdf.ln(3)

        else:
            pdf.set_font("Arial", size=12)
            pdf.multi_cell(0, 8, para)
            pdf.ln(5)

    pdf.output(filepath)
