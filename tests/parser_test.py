from src.parsers.docx_parser import parse_docx
from src.parsers.pdf_parser import parse_pdf
from src.parsers.template_extractor import extract_template
from src.parsers.section_splitter import split_sections

print("=== DOCX Parser ===")
docx_result = parse_docx("samples/sample_docx.docx")
print(docx_result["paragraphs"][:2])  # show first 2 paragraphs

print("\n=== PDF Parser ===")
pdf_result = parse_pdf("samples/sample_pdf.pdf")
print(pdf_result["pages"][:2])  # show first 2 pages

print("\n=== Template Extractor ===")
template_result = extract_template("samples/sample_docx.docx")
print(template_result["paragraphs"][:2])

print("\n=== Section Splitter ===")
sample_text = "INTRODUCTION:\nThis is intro\nMETHODS:\nStep1 content"
sections = split_sections(sample_text)
print(sections)
