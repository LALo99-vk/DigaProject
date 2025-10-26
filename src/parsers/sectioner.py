# src/parsers/sectioner.py
from typing import List, Optional, Union
from src.parsers.layout_schema import (
    LayoutDocument,
    ParagraphBlock,
    HeadingBlock,
    ListItemBlock,
    TableBlock,
    ImageBlock,
    PageBreakBlock,
)
from src.utils.logger import get_logger

log = get_logger("sectioner")

BlockTypeUnion = Union[
    ParagraphBlock,
    HeadingBlock,
    ListItemBlock,
    TableBlock,
    ImageBlock,
    PageBreakBlock,
]


class Section:
    """A logical document section grouped by headings or page breaks."""
    def __init__(self, title: Optional[str], blocks: List[BlockTypeUnion]):
        self.title: Optional[str] = title
        self.blocks: List[BlockTypeUnion] = blocks

    def _runs_to_text(self, runs) -> str:
        return " ".join(getattr(r, "text", "") for r in (runs or [])).strip()

    def _table_to_text(self, rows) -> str:
        lines: List[str] = []
        for row in (rows or []):
            row_text = " | ".join(
                "".join(getattr(r, "text", "") for r in getattr(cell, "runs", []))
                for cell in getattr(row, "cells", [])
            )
            lines.append(row_text)
        return "\n".join(lines)

    def text(self) -> str:
        """Plain text of blocks; tables→grid text, images→[IMAGE]."""
        parts: List[str] = []
        for b in self.blocks:
            if hasattr(b, "runs"):
                parts.append(self._runs_to_text(getattr(b, "runs", [])))
            elif hasattr(b, "rows"):
                parts.append(self._table_to_text(getattr(b, "rows", [])))
            elif isinstance(b, ImageBlock):
                parts.append("[IMAGE]")
            else:
                parts.append(str(b))
        return "\n\n".join(p for p in parts if p).strip()

    def __repr__(self) -> str:
        return f"<Section title={self.title!r} blocks={len(self.blocks)}>"


def split_into_sections(layout: LayoutDocument, heading_levels: int = 3) -> List[Section]:
    """
    Start a new section on Heading(level<=heading_levels) and at PageBreak.
    """
    sections: List[Section] = []
    current_blocks: List[BlockTypeUnion] = []
    current_title: Optional[str] = None

    for block in layout.blocks:
        if isinstance(block, HeadingBlock) and getattr(block, "level", 1) <= heading_levels:
            if current_blocks:
                sections.append(Section(current_title, current_blocks))
                log.debug("Section closed: %r (%d blocks)", current_title, len(current_blocks))
            current_title = " ".join(
                getattr(r, "text", "") for r in getattr(block, "runs", []) if getattr(r, "text", None)
            ).strip() or None
            current_blocks = [block]
        elif isinstance(block, PageBreakBlock):
            if current_blocks:
                sections.append(Section(current_title, current_blocks))
                log.debug("Section closed by page break: %r", current_title)
                current_blocks = []
                current_title = None
            sections.append(Section(None, [block]))
        else:
            current_blocks.append(block)

    if current_blocks:
        sections.append(Section(current_title, current_blocks))
        log.debug("Final section: %r (%d blocks)", current_title, len(current_blocks))

    log.info("Split document into %d sections", len(sections))
    return sections
