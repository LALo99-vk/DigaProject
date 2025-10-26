# src/outputs/layout_docx_writer.py
from __future__ import annotations
from pathlib import Path
from typing import Optional
from io import BytesIO
from base64 import b64decode

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from src.parsers.layout_schema import (
    LayoutDocument,
    ParagraphBlock,
    HeadingBlock,
    ListItemBlock,
    TableBlock,
    ImageBlock,
    PageBreakBlock,
    TextRun,
)

def _align_to_wd(a: Optional[str]):
    if a == "center":
        return WD_ALIGN_PARAGRAPH.CENTER
    if a == "right":
        return WD_ALIGN_PARAGRAPH.RIGHT
    if a == "justify":
        return WD_ALIGN_PARAGRAPH.JUSTIFY
    return WD_ALIGN_PARAGRAPH.LEFT

def _insert_page_number(paragraph):
    try:
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        paragraph._p.append(fld)
    except Exception:
        paragraph.add_run("{PAGE}")

def _set_paragraph_border(paragraph, border_spec: Optional[dict]):
    """
    Set paragraph borders. Accepts either:
      - a single-side spec with keys: type (top/bottom/left/right), sz (size), val, color, space
      - or a dict with keys for sides: {"top": {...}, "bottom": {...}}
    Size (sz) is OOXML 'sz' value (in eighths of a point). Common value: 4 or 8.
    """
    if not border_spec:
        return

    try:
        p = paragraph._p
        pPr = p.get_or_add_pPr()
        pBdr = pPr.find(qn("w:pBdr"))
        if pBdr is None:
            pBdr = OxmlElement("w:pBdr")
            pPr.append(pBdr)

        # Utility to create a side element
        def _make_side_element(side_name: str, spec: dict):
            el = OxmlElement(f"w:{side_name}")
            # OOXML 'sz' is in eighths of a point (use given or fallback 4)
            if "sz" in spec:
                el.set(qn("w:sz"), str(int(spec["sz"])))
            else:
                el.set(qn("w:sz"), "4")
            el.set(qn("w:val"), spec.get("val", "single"))
            if "color" in spec:
                el.set(qn("w:color"), spec["color"])
            if "space" in spec:
                el.set(qn("w:space"), str(int(spec["space"])))
            return el

        # If border_spec directly describes one side
        if "type" in border_spec and border_spec.get("type") in ("top", "bottom", "left", "right", "between", "bar"):
            side = border_spec["type"]
            el = _make_side_element(side, border_spec)
            pBdr.append(el)
        else:
            # multiple side dictionary expected
            for side in ("top", "bottom", "left", "right", "between", "bar"):
                if side in border_spec:
                    spec = border_spec[side] or {}
                    el = _make_side_element(side, spec)
                    pBdr.append(el)
    except Exception:
        # be resilient: don't crash writer if borders fail
        try:
            # best-effort: append a visible thin text rule as fallback
            paragraph.add_run("\n" + ("-" * 40) + "\n")
        except Exception:
            pass

def _set_section_columns(section, num_cols: int = 2, space_twips: int = 720):
    """
    Configure section columns. `space_twips` is gap between columns in twips (1 pt = 20 twips).
    """
    try:
        sect_pr = section._sectPr
        # Remove existing cols if present
        existing = sect_pr.find(qn("w:cols"))
        if existing is not None:
            sect_pr.remove(existing)
        cols = OxmlElement("w:cols")
        cols.set(qn("w:num"), str(int(num_cols)))
        cols.set(qn("w:space"), str(int(space_twips)))
        sect_pr.append(cols)
    except Exception:
        pass

def write_docx_from_layout(layout: LayoutDocument, out_path: str) -> None:
    outp = Path(out_path)
    outp.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()

    # Section setup (first section)
    sect = doc.sections[0]
    if layout.page_size and all(layout.page_size):
        try:
            # layout.page_size values are inches in your schema
            sect.page_width = Inches(layout.page_size[0])
            sect.page_height = Inches(layout.page_size[1])
        except Exception:
            pass
    if layout.margin_top:
        try:
            sect.top_margin = Inches(layout.margin_top)
        except Exception:
            pass
    if layout.margin_bottom:
        try:
            sect.bottom_margin = Inches(layout.margin_bottom)
        except Exception:
            pass
    if layout.margin_left:
        try:
            sect.left_margin = Inches(layout.margin_left)
        except Exception:
            pass
    if layout.margin_right:
        try:
            sect.right_margin = Inches(layout.margin_right)
        except Exception:
            pass

    # Default style
    try:
        s = doc.styles["Normal"]
        if layout.default_font:
            s.font.name = layout.default_font
        if layout.default_size_pt:
            s.font.size = Pt(layout.default_size_pt)
    except Exception:
        pass

    # Headers/footers
    try:
        if layout.headers:
            header = sect.header
            header_para = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
            header_para.text = layout.headers[0]
        if layout.footers:
            footer = sect.footer
            footer_para = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
            if "{PAGE}" in layout.footers[0]:
                footer_para.text = layout.footers[0].replace("{PAGE}", "")
                _insert_page_number(footer_para)
            else:
                footer_para.text = layout.footers[0]
    except Exception:
        pass

    # Blocks
    for block in layout.blocks:
        # --- Support explicit section start via a block that has `columns` attr ---
        # Many layouts may include a special block representing section metadata.
        cols = getattr(block, "columns", None)
        if cols:
            try:
                # create a new section and set columns
                new_sec = doc.add_section()
                num = cols.get("num", 2) if isinstance(cols, dict) else int(cols)
                space = cols.get("space", 720) if isinstance(cols, dict) else 720
                _set_section_columns(new_sec, num_cols=num, space_twips=space)
            except Exception:
                pass
            # continue to next block (no paragraph emitted for this metadata block)
            continue

        # --- Heading ---
        if isinstance(block, HeadingBlock):
            try:
                para = doc.add_heading(level=block.level or 1)
            except Exception:
                para = doc.add_paragraph()

            for run in block.runs:
                r = para.add_run(run.text or "")
                r.bold, r.italic, r.underline = run.bold, run.italic, run.underline
                if getattr(run, "font_name", None):
                    try:
                        r.font.name = run.font_name
                    except Exception:
                        pass
                if getattr(run, "font_size_pt", None):
                    try:
                        r.font.size = Pt(run.font_size_pt)
                    except Exception:
                        pass
            try:
                para.alignment = _align_to_wd(block.align)
            except Exception:
                pass

            # allow heading-level paragraph border
            _set_paragraph_border(para, getattr(block, "paragraph_border", None))

        # --- List item ---
        elif isinstance(block, ListItemBlock):
            style = "ListBullet" if block.list_type == "bulleted" else "ListNumber"
            para = doc.add_paragraph(style=style)
            for run in block.runs:
                rr = para.add_run(run.text or "")
                rr.bold, rr.italic, rr.underline = run.bold, run.italic, run.underline
                if getattr(run, "font_name", None):
                    try:
                        rr.font.name = run.font_name
                    except Exception:
                        pass
                if getattr(run, "font_size_pt", None):
                    try:
                        rr.font.size = Pt(run.font_size_pt)
                    except Exception:
                        pass
            try:
                para.alignment = _align_to_wd(block.align)
            except Exception:
                pass
            _set_paragraph_border(para, getattr(block, "paragraph_border", None))

        # --- Paragraph ---
        elif isinstance(block, ParagraphBlock):
            para = doc.add_paragraph()
            for run in block.runs:
                rr = para.add_run(run.text or "")
                rr.bold, rr.italic, rr.underline = run.bold, run.italic, run.underline
                if getattr(run, "font_name", None):
                    try:
                        rr.font.name = run.font_name
                    except Exception:
                        pass
                if getattr(run, "font_size_pt", None):
                    try:
                        rr.font.size = Pt(run.font_size_pt)
                    except Exception:
                        pass
            try:
                para.alignment = _align_to_wd(block.align)
            except Exception:
                pass

            # spacing and indent (best-effort)
            try:
                if block.spacing_before is not None:
                    # original code used multiplication by 72; keep but safe in try
                    para.paragraph_format.space_before = Pt(block.spacing_before * 72)
                if block.spacing_after is not None:
                    para.paragraph_format.space_after = Pt(block.spacing_after * 72)
                if block.indent_left is not None:
                    para.paragraph_format.left_indent = Inches(block.indent_left)
                if block.indent_firstline is not None:
                    para.paragraph_format.first_line_indent = Inches(block.indent_firstline)
            except Exception:
                pass

            # apply paragraph border if requested (dict or single-side spec)
            _set_paragraph_border(para, getattr(block, "paragraph_border", None))

        # --- Table ---
        elif isinstance(block, TableBlock):
            rows = len(block.rows)
            cols = len(block.rows[0].cells) if block.rows else 0
            if rows and cols:
                t = doc.add_table(rows=rows, cols=cols)
                if getattr(block, "style_name", None):
                    try:
                        t.style = block.style_name
                    except Exception:
                        pass
                for i, row in enumerate(block.rows):
                    for j, cell in enumerate(row.cells):
                        c = t.cell(i, j)
                        c.text = ""
                        para = c.paragraphs[0]
                        for run in cell.runs:
                            rr = para.add_run(run.text or "")
                            rr.bold, rr.italic, rr.underline = run.bold, run.italic, run.underline

        # --- Image ---
        elif isinstance(block, ImageBlock):
            if getattr(block, "image_bytes_b64", None):
                try:
                    data = b64decode(block.image_bytes_b64)
                    stream = BytesIO(data)
                    width = Inches(block.width_inches) if getattr(block, "width_inches", None) else None
                    height = Inches(block.height_inches) if getattr(block, "height_inches", None) else None
                    doc.add_picture(stream, width=width, height=height)
                except Exception:
                    doc.add_paragraph(block.alt_text or "[Image]")
            else:
                doc.add_paragraph(block.alt_text or "[Image]")

        # --- Page break ---
        elif isinstance(block, PageBreakBlock):
            doc.add_page_break()

        # --- Fallback unknown block: if dict-like or has text attribute, try to render ---
        else:
            # Try to render generic 'text' attribute or fallback to an empty paragraph
            text = getattr(block, "text", None)
            if text:
                p = doc.add_paragraph()
                p.add_run(str(text))
            else:
                doc.add_paragraph().add_run("")

    # Save
    try:
        doc.save(str(outp))
    except Exception:
        # Final fallback: attempt to write minimal doc
        try:
            basic = Document()
            basic.add_paragraph("Export error — see logs")
            basic.save(str(outp))
        except Exception:
            pass
