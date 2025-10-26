# backend/app/routes/transform.py

from fastapi import APIRouter, HTTPException, Request
import asyncio
from backend.app.models.transform import TransformRequest, TransformResponse
from src.rag.transformer import transform_document
from src.utils.logger import get_logger

router = APIRouter()
logger = get_logger("transform_api")


# ==============================
# Endpoint
# ==============================

@router.post("/", response_model=TransformResponse, summary="AI-powered document generation")
async def transform_endpoint(payload: TransformRequest, request: Request):
    """
    Transform a query/topic into a formatted document.

    Supports:
    - Summarization and expansion of content
    - Different tones/styles (formal, informal, academic, creative)
    - Inserting image/table placeholders
    - Using uploaded documents and/or web search for context
    """
    logger.info(
        "Transform request: query='%s', format=%s, use_docs=%s, use_web=%s, "
        "top_k=%d, summarize=%s, expand=%s, tone=%s, images=%s, tables=%s",
        payload.query,
        payload.format,
        payload.use_docs,
        payload.use_web,
        payload.top_k,
        payload.summarize,
        payload.expand,
        payload.tone,
        payload.add_images,
        payload.add_tables,
    )

    try:
        # Call the transformer with a timeout
        result = await asyncio.wait_for(
            transform_document(
                query=payload.query,
                format=payload.format.value,  # Enum -> string
                use_docs=payload.use_docs,
                use_web=payload.use_web,
                top_k=payload.top_k,
                summarize=payload.summarize,
                expand=payload.expand,
                tone=payload.tone,
                add_images=payload.add_images,
                add_tables=payload.add_tables,
            ),
            timeout=120.0,  # 2 minutes
        )

        # Safety check
        if not result.get("filename") or not result.get("path"):
            logger.error("Transform returned invalid result: %s", result)
            raise HTTPException(status_code=500, detail="Invalid generation result.")

        return TransformResponse(**result)

    except asyncio.TimeoutError:
        logger.error("Transformation timed out for query='%s'", payload.query)
        raise HTTPException(status_code=504, detail="Transformation timed out.")

    except Exception as e:
        logger.exception("Transformation failed for query='%s'", payload.query)
        raise HTTPException(status_code=500, detail=f"Transformation failed: {str(e)}")
