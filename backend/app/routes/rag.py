from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Tuple

from backend.app.models.schemas import (
    IndexPayload, IndexResponse,
    QueryPayload, QueryResponse, QueryResultItem,
)
from src.rag.store import InMemoryStore
from src.utils.logger import get_logger

router = APIRouter()
log = get_logger("api.rag")

# Global in-memory store (resets on restart)
STORE = InMemoryStore()


def safe_add_documents(texts: List[str]) -> None:
    """Helper to safely add docs to the store inside BackgroundTasks."""
    try:
        STORE.add_documents(texts)
        log.info("Indexed %d texts successfully", len(texts))
    except Exception as e:
        log.exception("Background indexing failed: %s", e)


@router.post("/index", response_model=IndexResponse)
def index_texts(payload: IndexPayload, background_tasks: BackgroundTasks):
    try:
        # Add indexing as a background job
        background_tasks.add_task(safe_add_documents, payload.texts)

        # Log a preview of texts for traceability
        preview = payload.texts[:2] if len(payload.texts) > 2 else payload.texts
        log.info("Queued %d texts for indexing. Preview: %s", len(payload.texts), preview)

        return IndexResponse(indexed=len(payload.texts))
    except Exception as e:
        log.exception("❌ Index failed")
        raise HTTPException(status_code=500, detail=f"Index failed: {e}") from e


@router.post("/query", response_model=QueryResponse)
def query(payload: QueryPayload):
    try:
        results: List[Tuple[str, float]] = STORE.query(
            q=payload.query,  # ✅ fixed here
            top_k=payload.top_k,
            min_similarity=payload.min_similarity,
        )

        log.info("Query='%s' -> %d results", payload.query, len(results))

        return QueryResponse(
            results=[QueryResultItem(text=text, score=score) for text, score in results]
        )
    except Exception as e:
        log.exception("❌ Query failed")
        raise HTTPException(status_code=500, detail=f"Query failed: {e}") from e
