# src/rag/orchestrator.py
import asyncio
from typing import List, Dict, Any, Optional

from src.rag.store import InMemoryStore
from src.rag.web_search import tavily_search
from src.rag.llm_providers import call_openai, fallback_rewrite
from src.utils.logger import get_logger
from src.parsers.layout_schema import LayoutDocument
from src.parsers.sectioner import split_into_sections, Section

logger = get_logger("orchestrator")
DOC_STORE = InMemoryStore()


def estimate_tokens_from_chars(chars: int) -> int:
    return max(1, chars // 4)


async def _call_llm_async(prompt: str, max_tokens: int) -> str:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: call_openai(prompt, max_tokens=max_tokens))


async def orchestrate_for_layout(
    layout: LayoutDocument,
    use_docs: bool = True,
    use_web: bool = False,
    top_k: int = 3,
    summarize: bool = False,
    expand: bool = False,
    tone: Optional[str] = None,
    max_tokens_per_section: int = 600,
    concurrency: int = 3,
) -> Dict[str, Any]:
    sections: List[Section] = split_into_sections(layout)
    results: List[Dict[str, Any]] = []
    sem = asyncio.Semaphore(max(1, int(concurrency)))

    logger.info(
        "Starting orchestrate_for_layout for %d sections (concurrency=%d, top_k=%d, summarize=%s, expand=%s, tone=%r)",
        len(sections), concurrency, top_k, summarize, expand, tone
    )

    async def _process_section(idx: int, sec: Section):
        async with sem:
            sec_text = sec.text() or ""
            ctx_parts: List[str] = []
            if sec_text.strip():
                ctx_parts.append(sec_text)
                if use_docs:
                    try:
                        hits = DOC_STORE.query(sec_text, top_k=top_k, min_similarity=0.20)
                        ctx_parts.extend([t for t, _ in hits])
                    except Exception as e:
                        logger.debug("Doc retrieval failed for section %d: %s", idx, e)
                if use_web:
                    try:
                        web_hits = await tavily_search(sec_text, count=top_k)
                        ctx_parts.extend([r.get("content", "") for r in web_hits if r.get("content")])
                    except Exception as e:
                        logger.debug("Web retrieval failed for section %d: %s", idx, e)

            prompt_ctx = "\n\n".join([p for p in ctx_parts if p])[:30000]
            parts = [
                "Rewrite and improve the following document section.",
                f"SECTION TITLE: {sec.title or 'Untitled'}",
                "CONTEXT (local doc + web retrievals):",
                prompt_ctx,
                "INSTRUCTIONS: Preserve the document’s style/format. Use placeholders [TABLE] or [IMAGE] if original had tables/images.",
            ]
            if summarize:
                parts.append("First, produce 4–6 bullet summary points, then rewrite the section.")
            if expand:
                parts.append("Expand with additional detail and examples.")
            if tone:
                parts.append(f"Write in a {tone} tone.")
            prompt = "\n\n".join(parts)

            if estimate_tokens_from_chars(len(prompt)) > max_tokens_per_section:
                prompt = prompt[: max_tokens_per_section * 4]

            try:
                generated = await _call_llm_async(prompt, max_tokens=max_tokens_per_section)
            except Exception as e:
                logger.warning("LLM failed for section %d: %s", idx, e)
                generated = fallback_rewrite(prompt)

            logger.info("Section %d done: orig=%d chars -> gen=%d chars", idx, len(sec_text), len(generated))
            return {"index": idx, "title": sec.title, "generated": (generated or "").strip(), "orig_len_chars": len(sec_text)}

    tasks = [asyncio.create_task(_process_section(i, s)) for i, s in enumerate(sections)]
    for t in asyncio.as_completed(tasks):
        try:
            res = await t
            results.append(res)
        except Exception as e:
            logger.exception("Section processing error: %s", e)

    results.sort(key=lambda x: x["index"])
    return {"sections": results}


# Compatibility shim so older imports don’t break (some modules import orchestrate_generation)
async def orchestrate_generation(*args, **kwargs):
    query = kwargs.get("query") or (args[0] if args else "")
    return {"query": query, "generated": "Use /layout/sections/* endpoints.", "sources": {"docs": [], "web": []}}
