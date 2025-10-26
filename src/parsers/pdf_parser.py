import PyPDF2
from pathlib import Path
from src.utils.logger import get_logger
logger = get_logger("parsers")

from typing import List, Dict

def parse_pdf(path: str | Path) -> Dict[str, List[str]]:
    """
    Extract text from each page of a PDF.
    Returns: {"pages": [str, ...]}
    """
    path = Path(path)
    logger.info(f"Parsing PDF file: {path}")
    pages: List[str] = []
    try:
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                pages.append(page.extract_text() or "")
    except Exception as e:
        logger.error(f"Failed to parse PDF {path}: {e}")
        raise
    logger.debug(f"Parsed {len(pages)} pages from {path}")
    return {"pages": pages}
