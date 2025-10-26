from typing import List
import re
from src.utils.logger import get_logger
logger = get_logger("parsers")


def split_sections(text: str) -> List[str]:
    """
    Split document text into sections using heading patterns.
    Uses naive regex:
    - Line starting with uppercase word(s) ending with colon.
    Returns list of section strings.
    """
    logger.info("Splitting text into sections")
    pattern = r"\n([A-Z][A-Za-z0-9 ]+):\n"
    raw_sections = re.split(pattern, text)
    
    sections: List[str] = []
    for i in range(1, len(raw_sections), 2):
        heading = raw_sections[i]
        content = raw_sections[i+1] if i+1 < len(raw_sections) else ""
        sections.append(f"{heading}:\n{content.strip()}")
    logger.debug(f"Split into {len(sections)} sections")
    return sections
