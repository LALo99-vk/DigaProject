# src/parsers/docx_layout.py
from __future__ import annotations
from pathlib import Path
from typing import List, Optional, Union
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.ns import qn

from .layout_schema import (
    LayoutDocument, ParagraphBlock, HeadingBlock, ListItemBlock,
    TableBlock, TableRow, TableCell, TextRun, ImageBlock, PageBreakBlock,
)

def _twips_to_inches(t: Optional[int]) -> Optional[float]:
    return round(t / 1440.0, 4) if t is not None else None

def _is_numbered(par: Paragraph) -> bool:
    numPr = getattr(getattr(par._p, "pPr", None), "numPr", None)
    return numPr is not None

def _is_heading(par: Paragraph) -> Optional[int]:
    style = (par.style.name or "").lower() if par.style else ""
    if style.startswith("heading"):
        for token in style.split():
            if token.isdigit():
                return max(1, min(6, int(token)))
        return 1
    return None

def _extract_runs(par: Paragraph) -> List[TextRun]:
    runs: List[TextRun] = []
    for r in par.runs:
        try:
            if r._element.xpath(".//pic:pic"):
                # Inline image detected → placeholder run
                return [TextRun(text="[Image]")]
        except Exception:
            pass

        font_name, font_size_pt = None, None
        try:
            font_name = getattr(r.font, "name", None) if getattr(r, "font", None) else None
            font_size_pt = float(r.font.size.pt) if getattr(r, "font", None) and r.font.size else None
        except Exception:
            pass

        runs.append(TextRun(
            text=r.text or "",
            bold=bool(r.bold),
            italic=bool(r.italic),
            underline=bool(r.underline),
            font_name=font_name,
            font_size_pt=font_size_pt
        ))
    return runs

def _paragraph_block(par: Paragraph) -> ParagraphBlock:
    runs = _extract_runs(par)
    align_map = {0: "left", 1: "center", 2: "right", 3: "justify"}
    align_val = None
    try:
        align_val = align_map.get(par.alignment.value, None) if par.alignment else None
    except Exception:
        pass

    ppr = getattr(par._p, "pPr", None)
    spacing_before = spacing_after = indent_left = indent_first = None
    try:
        if getattr(ppr, "spacing", None):
            spacing_before = _twips_to_inches(getattr(ppr.spacing, "before", None))
            spacing_after = _twips_to_inches(getattr(ppr.spacing, "after", None))
        if getattr(ppr, "ind", None):
            indent_left = _twips_to_inches(getattr(ppr.ind, "left", None))
            indent_first = _twips_to_inches(getattr(ppr.ind, "firstLine", None))
    except Exception:
        pass

    return ParagraphBlock(
        runs=runs,
        align=align_val,
        spacing_before=spacing_before,
        spacing_after=spacing_after,
        indent_left=indent_left,
        indent_firstline=indent_first,
        style_name=par.style.name if par.style else None
    )

def _list_item_block(par: Paragraph) -> ListItemBlock:
    list_type = "numbered" if _is_numbered(par) else "bulleted"
    level = 0
    ppr = getattr(par._p, "pPr", None)
    if getattr(ppr, "outlineLvl", None) is not None:
        try:
            level = int(ppr.outlineLvl.val)
        except Exception:
            level = 0

    base = _paragraph_block(par)
    return ListItemBlock(
        runs=base.runs,
        align=base.align,
        spacing_before=base.spacing_before,
        spacing_after=base.spacing_after,
        indent_left=base.indent_left,
        indent_firstline=base.indent_firstline,
        style_name=base.style_name,
        list_type=list_type,
        level=level
    )

def _heading_block(par: Paragraph, level: int) -> HeadingBlock:
    base = _paragraph_block(par)
    return HeadingBlock(
        runs=base.runs,
        align=base.align,
        spacing_before=base.spacing_before,
        spacing_after=base.spacing_after,
        indent_left=base.indent_left,
        indent_firstline=base.indent_firstline,
        style_name=base.style_name,
        level=level
    )

def _table_block(tbl: Table) -> TableBlock:
    rows: List[TableRow] = []
    for row in tbl.rows:
        cells: List[TableCell] = []
        for cell in row.cells:
            runs: List[TextRun] = []
            for p in cell.paragraphs:
                runs.extend(_extract_runs(p))
                if len(cell.paragraphs) > 1:
                    runs.append(TextRun(text="\n"))
            cells.append(TableCell(runs=runs))
        rows.append(TableRow(cells=cells))
    return TableBlock(rows=rows, style_name=tbl.style.name if tbl.style else None)

def extract_docx_layout(path: Union[str, Path]) -> LayoutDocument:
    path = Path(path)
    doc = Document(path)

    # Page and margin
    sect = doc.sections[0]
    page_size = (round(sect.page_width.inches, 4), round(sect.page_height.inches, 4))
    margins = {
        "top": round(sect.top_margin.inches, 4),
        "bottom": round(sect.bottom_margin.inches, 4),
        "left": round(sect.left_margin.inches, 4),
        "right": round(sect.right_margin.inches, 4),
    }

    # Headers & Footers
    headers: List[str] = []
    footers: List[str] = []
    try:
        for s in doc.sections:
            hdr_text = "\n".join(p.text for p in s.header.paragraphs if p.text).strip()
            ftr_text = "\n".join(p.text for p in s.footer.paragraphs if p.text).strip()
            if hdr_text and hdr_text not in headers:
                headers.append(hdr_text)
            if ftr_text and ftr_text not in footers:
                footers.append(ftr_text)
    except Exception:
        pass

    # Extract blocks
    blocks: List = []
    body = doc._body._body
    for el in body.iterchildren():
        if el.tag == qn("w:p"):
            p = Paragraph(el, doc)
            # Detect page break
            is_page_break = any(
                (br.tag == qn("w:br") and br.get(qn("w:type")) == "page")
                for r in p.runs for br in getattr(r._r, "iterchildren", lambda: [])()
            )
            if is_page_break:
                blocks.append(PageBreakBlock())
                continue

            level = _is_heading(p)
            if level:
                blocks.append(_heading_block(p, level))
            elif _is_numbered(p) or (p.style and "list" in (p.style.name or "").lower()):
                blocks.append(_list_item_block(p))
            else:
                blocks.append(_paragraph_block(p))

        elif el.tag == qn("w:tbl"):
            tbl = Table(el, doc)
            blocks.append(_table_block(tbl))

    # Default font
    default_font = "Calibri"
    try:
        default_font = sect.footer.part.element.xpath("string(//w:rFonts/@w:ascii)") or "Calibri"
    except Exception:
        pass

    return LayoutDocument(
        source_path=str(path),
        page_size=page_size,
        margin_top=margins["top"],
        margin_bottom=margins["bottom"],
        margin_left=margins["left"],
        margin_right=margins["right"],
        default_font=default_font,
        default_size_pt=11.0,
        headers=headers,
        footers=footers,
        blocks=blocks
    )
