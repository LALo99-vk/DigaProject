#!/usr/bin/env python3
"""
Usage:
    python scripts/run_layout_extract.py <input.(docx|pdf)> <output.docx>
"""
import sys
import logging
from pathlib import Path

from src.parsers.docx_layout import extract_docx_layout
from src.parsers.pdf_layout import extract_pdf_layout
from src.outputs.layout_docx_writer import write_docx_from_layout

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("layout-extract")

def main():
    if len(sys.argv) < 3:
        logger.error("Usage: python scripts/run_layout_extract.py <input.(docx|pdf)> <output.docx>")
        sys.exit(1)

    src = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()

    if not src.exists():
        logger.error(f"Source not found: {src}")
        sys.exit(1)

    try:
        if src.suffix.lower() == ".docx":
            logger.info(f"Extracting layout from DOCX: {src}")
            layout = extract_docx_layout(src)
        elif src.suffix.lower() == ".pdf":
            logger.info(f"Extracting layout from PDF: {src}")
            layout = extract_pdf_layout(src)
        else:
            logger.error("Unsupported file format. Use .docx or .pdf")
            sys.exit(1)

        logger.info(f"Rebuilding DOCX -> {out}")
        write_docx_from_layout(layout, str(out))
        logger.info(f"✅ Rebuilt DOCX saved: {out}")

    except Exception as e:
        logger.exception(f"❌ Failed to process {src}: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
