# src/parsers/layout_schema.py
from __future__ import annotations
from typing import List, Literal, Optional, Tuple, Union
from pydantic import BaseModel, Field, validator

# -------------------------
# Block Type Literal
# -------------------------
BlockType = Literal["heading", "paragraph", "list_item", "table", "image", "page_break"]

# -------------------------
# Text Run (Rich Text)
# -------------------------
class TextRun(BaseModel):
    """Represents a span of text with formatting."""
    text: str
    bold: bool = False
    italic: bool = False
    underline: bool = False
    font_name: Optional[str] = Field(None, description="Font name, e.g., Arial")
    font_size_pt: Optional[float] = Field(None, description="Font size in points")

    @validator("font_size_pt")
    def font_size_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError("font_size_pt must be positive")
        return v

# -------------------------
# Paragraph Block
# -------------------------
class ParagraphBlock(BaseModel):
    """Represents a paragraph of text."""
    # Use a plain default literal value for Pydantic v2 compatibility
    type: BlockType = "paragraph"
    runs: List[TextRun] = Field(default_factory=list)
    align: Optional[Literal["left", "center", "right", "justify"]] = None
    spacing_before: Optional[float] = None
    spacing_after: Optional[float] = None
    indent_left: Optional[float] = None
    indent_firstline: Optional[float] = None
    style_name: Optional[str] = None

    @validator("spacing_before", "spacing_after", "indent_left", "indent_firstline")
    def non_negative(cls, v):
        if v is not None and v < 0:
            raise ValueError("Spacing and indent must be non-negative")
        return v

# -------------------------
# Heading Block
# -------------------------
class HeadingBlock(ParagraphBlock):
    """Represents a heading with levels 1-6."""
    type: BlockType = "heading"
    level: int = Field(1, ge=1, le=6)

# -------------------------
# List Item Block
# -------------------------
class ListItemBlock(ParagraphBlock):
    """Represents a list item, either bulleted or numbered."""
    type: BlockType = "list_item"
    list_type: Literal["bulleted", "numbered"] = "bulleted"
    level: int = Field(0, ge=0)

# -------------------------
# Table Blocks
# -------------------------
class TableCell(BaseModel):
    """Represents a single cell in a table."""
    runs: List[TextRun] = Field(default_factory=list)
    colspan: Optional[int] = Field(1, ge=1)
    rowspan: Optional[int] = Field(1, ge=1)

class TableRow(BaseModel):
    """Represents a row in a table."""
    cells: List[TableCell]

    @validator("cells")
    def at_least_one_cell(cls, v):
        if len(v) == 0:
            raise ValueError("TableRow must have at least one TableCell")
        return v

class TableBlock(BaseModel):
    """Represents a table block."""
    type: BlockType = "table"
    rows: List[TableRow]
    style_name: Optional[str] = None
    col_widths: Optional[List[float]] = None

    @validator("rows")
    def at_least_one_row(cls, v):
        if len(v) == 0:
            raise ValueError("TableBlock must have at least one TableRow")
        return v

    @validator("col_widths")
    def widths_positive(cls, v):
        if v and any(width <= 0 for width in v):
            raise ValueError("All col_widths must be positive")
        return v

# -------------------------
# Image Block
# -------------------------
class ImageBlock(BaseModel):
    """Represents an image block."""
    type: BlockType = "image"
    image_bytes_b64: Optional[str] = None
    filename: Optional[str] = None
    width_inches: Optional[float] = None
    height_inches: Optional[float] = None
    alt_text: Optional[str] = None

    @validator("width_inches", "height_inches")
    def size_positive(cls, v):
        if v is not None and v <= 0:
            raise ValueError("Width and height must be positive")
        return v

# -------------------------
# Page Break Block
# -------------------------
class PageBreakBlock(BaseModel):
    """Represents a page break."""
    type: BlockType = "page_break"

# -------------------------
# Full Document
# -------------------------
class LayoutDocument(BaseModel):
    """Represents an entire document with metadata and blocks."""
    source_path: Optional[str] = None
    page_size: Optional[Tuple[float, float]] = Field(None, description="Page width and height (in inches)")
    margin_top: Optional[float] = Field(None, ge=0)
    margin_bottom: Optional[float] = Field(None, ge=0)
    margin_left: Optional[float] = Field(None, ge=0)
    margin_right: Optional[float] = Field(None, ge=0)
    default_font: Optional[str] = None
    default_size_pt: Optional[float] = Field(None, ge=1)

    headers: List[str] = Field(default_factory=list, description="Header text per section (or global)")
    footers: List[str] = Field(default_factory=list, description="Footer text per section (or global)")
    page_number_format: Optional[str] = Field(None, description="Page number format template, if recognized")

    blocks: List[
        Union[ParagraphBlock, HeadingBlock, ListItemBlock, TableBlock, ImageBlock, PageBreakBlock]
    ] = Field(default_factory=list)

    @validator("page_size")
    def page_size_valid(cls, v):
        if v is not None:
            if v[0] <= 0 or v[1] <= 0:
                raise ValueError("Page width and height must be positive")
        return v
