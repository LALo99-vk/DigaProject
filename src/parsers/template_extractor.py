from docx import Document
from pathlib import Path
from src.utils.logger import get_logger
logger = get_logger("parsers")

from typing import Dict, List

def extract_template(path: str | Path) -> Dict[str, List[Dict]]:
    """
    Extract basic template info from a DOCX:
    paragraph text, style, and heading info.
    Returns:
    {
        "paragraphs": [
            {"text": str, "style": str, "is_heading": bool}, ...
        ]
    }
    """
    path = Path(path)
    logger.info(f"Extracting template from DOCX: {path}")
    doc = Document(path)
    template: List[Dict] = []
    for p in doc.paragraphs:
        text = p.text or ""
        style = p.style.name if p.style else "Normal"
        is_heading = style.lower().startswith("heading")
        template.append({"text": text, "style": style, "is_heading": is_heading})
    logger.debug(f"Extracted template with {len(template)} paragraphs from {path}")
    return {"paragraphs": template}
