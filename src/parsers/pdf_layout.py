from __future__ import annotations
from pathlib import Path
from typing import List
import pdfplumber
from collections import Counter

from .layout_schema import (
    LayoutDocument, ParagraphBlock, HeadingBlock, TableBlock,
    TableRow, TableCell, TextRun, PageBreakBlock
)

def _normalize_text(s: str) -> str:
    return " ".join((s or "").split())

def extract_pdf_layout(path: str | Path) -> LayoutDocument:
    path = Path(path)
    blocks: List = []
    page_w = page_h = None
    margin_guess = 0.5  # inches, heuristic

    with pdfplumber.open(path) as pdf:
        for pageno, page in enumerate(pdf.pages, start=1):
            if pageno == 1:
                page_w = round(page.width / 72.0, 4)
                page_h = round(page.height / 72.0, 4)

            # font sizes
            chars = page.chars or []
            font_sizes = [c.get("size", 0) for c in chars if c.get("size")]
            max_font = max(font_sizes, default=0)
            normal_font = Counter(font_sizes).most_common(1)[0][0] if font_sizes else max_font
            heading_threshold = max_font * 0.9 if max_font > 0 else 0

            # tables
            tables = page.extract_tables() or []
            for t in tables:
                rows = []
                for row in t:
                    cells = []
                    for celltext in row:
                        cell_text = _normalize_text(celltext or "")
                        cells.append(TableCell(runs=[TextRun(text=cell_text)]))
                    rows.append(TableRow(cells=cells))
                if rows:
                    blocks.append(TableBlock(rows=rows, style_name=None))

            # words → paragraphs / headings
            words = page.extract_words(x_tolerance=2, y_tolerance=2) or []
            para_buf: List[str] = []
            last_top = None

            for w in words:
                text = _normalize_text(w.get("text", ""))
                if not text:
                    continue

                size = w.get("size", normal_font)

                if heading_threshold and size >= heading_threshold:
                    if para_buf:
                        blocks.append(ParagraphBlock(runs=[TextRun(text=" ".join(para_buf))]))
                        para_buf = []
                    blocks.append(HeadingBlock(runs=[TextRun(text=text)], level=2))
                else:
                    top = w.get("top", None)
                    if last_top is not None and top is not None and (top - last_top) > 15:
                        blocks.append(ParagraphBlock(runs=[TextRun(text=" ".join(para_buf))]))
                        para_buf = []
                    para_buf.append(text)
                    last_top = top

            if para_buf:
                blocks.append(ParagraphBlock(runs=[TextRun(text=" ".join(para_buf))]))

            if pageno < len(pdf.pages):
                blocks.append(PageBreakBlock())

    return LayoutDocument(
        source_path=str(path),
        page_size=(page_w, page_h) if (page_w and page_h) else None,
        margin_top=margin_guess,
        margin_bottom=margin_guess,
        margin_left=margin_guess,
        margin_right=margin_guess,
        default_font="Times New Roman",
        default_size_pt=11.0,
        blocks=blocks,
    )
