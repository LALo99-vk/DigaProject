from typing import List

def chunk_text(text: str, max_chars: int = 1000) -> List[str]:
    """
    Splits text into character-based chunks of at most `max_chars`,
    respecting paragraph boundaries.

    Args:
        text (str): The input text to be split.
        max_chars (int): Maximum number of characters per chunk.

    Returns:
        List[str]: List of text chunks.
    """
    if not text or max_chars <= 0:
        return []

    chunks = []
    current = ""

    for paragraph in text.splitlines():
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        sep = "\n" if current else ""
        if len(current) + len(paragraph) + len(sep) > max_chars:
            if current:
                chunks.append(current)
            current = paragraph
        else:
            current += sep + paragraph

    if current:
        chunks.append(current)

    return chunks
