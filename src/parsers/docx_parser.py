from docx import Document
from typing import List, Dict, Any
from src.utils.logger import get_logger
logger = get_logger("parsers")

from pathlib import Path

def parse_docx(path: str | Path) -> Dict[str, Any]:
    """
    Extract paragraphs and basic style info from a DOCX.
    Returns:
    {
        "paragraphs": [
            {"text": str, "style": str, "is_heading": bool}, ...
        ]
    }
    """
    path = Path(path)
    logger.info(f"Parsing DOCX file: {path}")
    doc = Document(path)
    paragraphs: List[Dict[str, Any]] = []
    for p in doc.paragraphs:
        text = p.text or ""
        style = p.style.name if p.style is not None else "Normal"
        is_heading = style.lower().startswith("heading")
        paragraphs.append({"text": text, "style": style, "is_heading": is_heading})
    logger.debug(f"Parsed {len(paragraphs)} paragraphs from {path}")
    return {"paragraphs": paragraphs}
