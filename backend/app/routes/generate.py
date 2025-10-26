# backend/app/routes/generate.py
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import Optional
from src.rag.orchestrator import orchestrate_generation, orchestrate_for_layout
from src.parsers.layout_schema import LayoutDocument
from src.utils.logger import get_logger
import asyncio

router = APIRouter()
logger = get_logger("api.generate")


# -------------------------
# Pydantic request models
# -------------------------
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3)
    use_docs: bool = Field(True)
    use_web: bool = Field(False)
    top_k: int = Field(3, ge=1, le=10)
    summarize: bool = Field(False)
    expand: bool = Field(False)
    tone: Optional[str] = Field(None)
    max_tokens: int = Field(800, ge=64, le=8000)


class LayoutGenerateRequest(BaseModel):
    layout: LayoutDocument
    use_docs: bool = Field(True)
    use_web: bool = Field(False)
    top_k: int = Field(3, ge=1, le=10)
    summarize: bool = Field(False)
    expand: bool = Field(False)
    tone: Optional[str] = Field(None)
    max_tokens_per_section: int = Field(600, ge=64, le=4000)
    concurrency: int = Field(3, ge=1, le=8)


# -------------------------
# Single-shot endpoint
# -------------------------
@router.post("/query", summary="Single-shot query -> generation")
async def generate_query(payload: QueryRequest = Body(...)):
    """
    Generate a single-shot answer using retrieval (optional) + LLM.
    Returns: { query, generated, sources }
    """
    try:
        # orchestrate_generation is async in the orchestrator module
        result = await orchestrate_generation(
            query=payload.query,
            use_docs=payload.use_docs,
            use_web=payload.use_web,
            top_k=payload.top_k,
            summarize=payload.summarize,
            expand=payload.expand,
            tone=payload.tone,
            max_tokens=payload.max_tokens,
        )
        return result
    except Exception as e:
        logger.exception("Single-shot generation failed")
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")


# -------------------------
# Layout-driven endpoint (per-section)
# -------------------------
@router.post("/layout", summary="Generate per-section content for a LayoutDocument")
async def generate_from_layout(payload: LayoutGenerateRequest = Body(...)):
    """
    Given a LayoutDocument (extracted), run per-section generation and return
    synthesized sections.
    Response: { sections: [{index, title, generated, orig_len_chars}, ...] }
    """
    try:
        # call orchestrate_for_layout which is async
        result = await orchestrate_for_layout(
            layout=payload.layout,
            use_docs=payload.use_docs,
            use_web=payload.use_web,
            top_k=payload.top_k,
            summarize=payload.summarize,
            expand=payload.expand,
            tone=payload.tone,
            max_tokens_per_section=payload.max_tokens_per_section,
            concurrency=payload.concurrency,
        )
        return result
    except Exception as e:
        logger.exception("Layout generation failed")
        raise HTTPException(status_code=500, detail=f"Layout generation failed: {e}")
