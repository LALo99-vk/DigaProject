# src/parsers/layout_updater.py
from typing import List, Dict, Any
from src.parsers.layout_schema import (
    LayoutDocument, ParagraphBlock, TextRun, HeadingBlock,
    TableBlock, ImageBlock, PageBreakBlock
)
from src.parsers.sectioner import split_into_sections, Section
from src.utils.logger import get_logger

log = get_logger("layout_updater")


def text_to_paragraph_blocks(text: str) -> List[ParagraphBlock]:
    """
    Convert blank-line-separated text into ParagraphBlock list.
    """
    paras = [p.strip() for p in (text or "").split("\n\n") if p.strip()]
    blocks: List[ParagraphBlock] = []
    for p in paras:
        blocks.append(ParagraphBlock(runs=[TextRun(text=p)]))
    if not blocks:
        blocks.append(ParagraphBlock(runs=[TextRun(text="")]))
    return blocks


def replace_sections_in_layout(
    layout: LayoutDocument,
    generated_sections: List[Dict[str, Any]],
    preserve_non_text: bool = True,
) -> LayoutDocument:
    """
    Replace each section's non-heading text content with AI-generated paragraphs,
    while preserving the relative order of non-text blocks (tables, images, page breaks).

    Behavior:
     - Keeps heading block (if the section starts with one).
     - Iterates original section blocks in order.
       - For non-text blocks (TableBlock/ImageBlock/PageBreakBlock) -> always append (keeps order).
       - For text blocks (ParagraphBlock/ListItemBlock/etc.):
           * If a generated replacement exists for this section, it will be inserted once at the
             first encountered text-block position (replacing all original text blocks).
           * If no generated content, original text blocks are preserved.
     - If generated content exists but there were zero original text blocks, generated text is appended
       after the heading (or at the end of section) so the replacement still occurs.
    """
    # build map from index -> generated entry
    gen_map: Dict[int, Dict[str, Any]] = {}
    for g in generated_sections:
        try:
            idx = int(g["index"])
            gen_map[idx] = g
        except Exception:
            log.warning("Invalid generated section entry (skipping): %r", g)

    sections: List[Section] = split_into_sections(layout)
    new_blocks: List = []

    log.info("Replacing content in %d sections (incoming %d)", len(sections), len(generated_sections))

    for idx, sec in enumerate(sections):
        # keep heading if present as the first block
        first = sec.blocks[0] if sec.blocks else None
        if isinstance(first, HeadingBlock):
            new_blocks.append(first)

        generated_entry = gen_map.get(idx)
        generated_text = str(generated_entry.get("generated", "")).strip() if generated_entry else ""

        inserted_generated = False
        saw_any_text_block = False

        # iterate original blocks and preserve non-text order
        for b in sec.blocks:
            # skip heading since we already preserved it
            if isinstance(b, HeadingBlock):
                continue

            # Non-text blocks (keep in-place)
            if isinstance(b, (TableBlock, ImageBlock, PageBreakBlock)):
                # If we haven't yet inserted generated text but the generated should come
                # **before** this non-text block (i.e. original had text before the table),
                # we must check whether insertion already happened. But simpler & safe approach:
                # - If generated should replace text blocks, we insert generated at the first place
                #   we encounter a text block. Non-text blocks are appended in their original positions.
                new_blocks.append(b)
                continue

            # Text-like block (ParagraphBlock / list items)
            saw_any_text_block = True
            if generated_text and not inserted_generated:
                # Insert generated paragraphs in place of all original text blocks (once)
                new_blocks.extend(text_to_paragraph_blocks(generated_text))
                inserted_generated = True
                # Do NOT append original text block(s) — they are replaced
            else:
                # No generated content for this section -> keep original text blocks
                if not generated_text:
                    new_blocks.append(b)
                # else generated_text exists but already inserted -> skip originals

        # If generated content exists but we never encountered any text blocks (e.g., section only had heading + tables)
        # then append generated text right after heading (or at end of doc) to ensure replacement occurs.
        if generated_text and not inserted_generated:
            log.debug("Section %d had no text blocks; appending generated content at end of section", idx)
            new_blocks.extend(text_to_paragraph_blocks(generated_text))
            inserted_generated = True

        # If preserve_non_text is True, nothing more to do because we already appended non-text items in order.
        # If preserve_non_text is False, non-text blocks were already appended above; the flag can be used to modify behavior.

    layout.blocks = new_blocks
    log.info("Layout updated: now contains %d top-level blocks", len(new_blocks))
    return layout
