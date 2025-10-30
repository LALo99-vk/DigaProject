# backend/app/routes/layout.py
import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, validator
from pathlib import Path
from datetime import datetime
import uuid
import aiofiles
from typing import Optional, List, Dict, Any

from redis import Redis
from rq import Queue
from rq.job import Job

from src.parsers.layout_schema import LayoutDocument, ImageBlock
from src.parsers.docx_layout import extract_docx_layout
from src.parsers.pdf_layout import extract_pdf_layout
from src.outputs.layout_docx_writer import write_docx_from_layout
from src.parsers.sectioner import split_into_sections
from src.parsers.layout_updater import replace_sections_in_layout
from src.rag.orchestrator import orchestrate_for_layout
from src.utils.logger import get_logger

router = APIRouter()
log = get_logger("api.layout")

UPLOAD_DIR = Path("data/uploads")
OUTPUT_DIR = Path("data/outputs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_conn = Redis.from_url(REDIS_URL)
q = Queue(os.getenv("RQ_QUEUE", "default"), connection=redis_conn)

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))  # simple size guard


# -------- Extract --------
@router.post("/extract", response_model=LayoutDocument, summary="Extract layout from DOCX/PDF")
async def extract_layout(file: UploadFile = File(...)):
    filename = (file.filename or "upload").strip()
    suffix = (Path(filename).suffix or "").lower()
    if suffix not in {".docx", ".pdf"}:
        raise HTTPException(status_code=400, detail="Only .docx or .pdf supported")

    unique = f"{uuid.uuid4().hex}_{filename}"
    dest = UPLOAD_DIR / unique

    total = 0
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024
    try:
        async with aiofiles.open(dest, "wb") as out_file:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(status_code=413, detail=f"File too large (> {MAX_UPLOAD_MB} MB)")
                await out_file.write(chunk)
    finally:
        await file.close()

    try:
        layout = extract_docx_layout(dest) if suffix == ".docx" else extract_pdf_layout(dest)
    except Exception as e:
        log.exception("Layout extraction failed for %s", filename)
        raise HTTPException(status_code=500, detail=f"Layout extraction failed: {e}") from e

    return layout


# -------- Extract from existing uploaded file --------
class ExtractExistingRequest(BaseModel):
    filename: str = Field(..., description="Filename previously saved under data/uploads")


@router.post("/extract-existing", response_model=LayoutDocument, summary="Extract layout from an already uploaded file")
def extract_layout_existing(payload: ExtractExistingRequest):
    log.info("extract-existing requested for '%s'", payload.filename)
    dest = UPLOAD_DIR / payload.filename
    if not dest.exists():
        raise HTTPException(status_code=404, detail="Uploaded file not found")

    suffix = dest.suffix.lower()
    if suffix not in {".docx", ".pdf"}:
        raise HTTPException(status_code=400, detail="Only .docx or .pdf supported")

    try:
        layout = extract_docx_layout(dest) if suffix == ".docx" else extract_pdf_layout(dest)
        # Basic telemetry to help debug empty renders
        try:
            num_blocks = len(getattr(layout, "blocks", []) or [])
        except Exception:
            num_blocks = -1
        log.info("extract-existing done for '%s' -> %d blocks", payload.filename, num_blocks)
        return layout
    except Exception as e:
        log.exception("Layout extraction failed for %s", payload.filename)
        raise HTTPException(status_code=500, detail=f"Layout extraction failed: {e}") from e


# -------- Rebuild --------
class RebuildRequest(BaseModel):
    layout: LayoutDocument = Field(..., description="LayoutDocument JSON to render")
    filename: Optional[str] = Field(None, description="Optional output .docx filename")


@router.post("/rebuild", summary="Rebuild a DOCX from LayoutDocument JSON")
def rebuild_docx(payload: RebuildRequest, download: bool = Query(False)):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_name = payload.filename or f"rebuilt_{ts}.docx"
    if not out_name.lower().endswith(".docx"):
        out_name += ".docx"
    out_path = OUTPUT_DIR / out_name

    try:
        write_docx_from_layout(payload.layout, str(out_path))
    except Exception as e:
        log.exception("Failed to rebuild DOCX")
        raise HTTPException(status_code=500, detail=f"Rebuild failed: {e}") from e

    if download:
        return FileResponse(
            path=str(out_path),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=out_name,
        )
    return {"filename": out_name, "path": str(out_path)}


# -------- Optional background job (Step 10 reuse) --------
@router.post("/transform-upload-job", summary="Upload file and run per-section generation in a background job")
async def transform_upload_job(
    file: UploadFile = File(...),
    use_docs: bool = Query(True),
    use_web: bool = Query(False),
    top_k: int = Query(3, ge=1, le=10),
    summarize: bool = Query(False),
    expand: bool = Query(False),
    tone: Optional[str] = Query(None),
    max_tokens_per_section: int = Query(600, ge=64, le=4000),
    concurrency: int = Query(3, ge=1, le=8),
):
    # ensure worker importable by RQ workers
    from src.jobs.worker import process_transform_job  # noqa: F401

    filename = (file.filename or "upload").strip()
    suffix = (Path(filename).suffix or "").lower()
    if suffix not in {".docx", ".pdf"}:
        raise HTTPException(status_code=400, detail="Only .docx or .pdf files are supported")

    unique = f"{uuid.uuid4().hex}_{filename}"
    dest = UPLOAD_DIR / unique
    try:
        async with aiofiles.open(dest, "wb") as out_file:
            while chunk := await file.read(1024 * 1024):
                await out_file.write(chunk)
    finally:
        await file.close()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_name = f"rebuilt_transformed_{ts}.docx"
    options = {
        "use_docs": use_docs,
        "use_web": use_web,
        "top_k": top_k,
        "summarize": summarize,
        "expand": expand,
        "tone": tone,
        "max_tokens_per_section": max_tokens_per_section,
        "concurrency": concurrency,
        "timestamp": ts,
        "out_name": out_name,
    }

    job = q.enqueue(
        "src.jobs.worker.process_transform_job",
        str(dest),
        filename,
        options,
        job_timeout=60 * 60 * 2,
    )
    log.info("Enqueued transform job %s for %s", job.id, filename)
    return {"job_id": job.id, "status": "queued"}


# -------- Job status / result --------
@router.get("/job/{job_id}", summary="Get job status")
def get_job_status(job_id: str):
    try:
        job = Job.fetch(job_id, connection=redis_conn)
    except Exception:
        raise HTTPException(status_code=404, detail="Job not found")

    return JSONResponse({
        "id": job.id,
        "status": job.get_status(),
        "result": job.result if job.is_finished else None,
        "meta": job.meta,
    })


@router.get("/job/{job_id}/result", summary="Download job result file (if ready)")
def get_job_result(job_id: str):
    try:
        job = Job.fetch(job_id, connection=redis_conn)
    except Exception:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.is_finished and job.meta and job.meta.get("result_file"):
        return FileResponse(
            path=job.meta["result_file"],
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=Path(job.meta["result_file"]).name,
        )
    if job.is_failed:
        raise HTTPException(status_code=500, detail={"status": "failed", "meta": job.meta})
    raise HTTPException(status_code=202, detail="Job not finished yet")


# -------- Step 11: Section-level endpoints --------
class SectionsPreviewRequest(BaseModel):
    layout: LayoutDocument

class SectionPreview(BaseModel):
    index: int
    title: Optional[str]
    text: str
    has_table: bool = False
    has_image: bool = False

@router.post("/sections/preview", summary="Break a LayoutDocument into sections")
def sections_preview(payload: SectionsPreviewRequest):
    secs = split_into_sections(payload.layout)
    out: List[SectionPreview] = []
    for i, s in enumerate(secs):
        txt = s.text()
        has_tbl = any(hasattr(b, "rows") for b in s.blocks)
        has_img = any(isinstance(b, ImageBlock) for b in s.blocks)
        out.append(SectionPreview(index=i, title=s.title, text=txt, has_table=has_tbl, has_image=has_img))
    return {"sections": [o.dict() for o in out]}


class SectionsGenerateRequest(BaseModel):
    layout: LayoutDocument
    indices: List[int] = Field(..., description="Section indices to generate")
    use_docs: bool = True
    use_web: bool = False
    top_k: int = 3
    summarize: bool = False
    expand: bool = False
    tone: Optional[str] = None
    max_tokens_per_section: int = 600
    concurrency: int = 3

    @validator("indices")
    def _non_empty(cls, v):
        if not v:
            raise ValueError("indices cannot be empty")
        return v


@router.post("/sections/generate", summary="Generate only specific sections")
async def sections_generate(payload: SectionsGenerateRequest):
    gen = await orchestrate_for_layout(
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
    by_idx = {s["index"]: s for s in gen["sections"]}
    missing = [i for i in payload.indices if i not in by_idx]
    if missing:
        log.warning("Requested section indices not found in generation result: %s", missing)
    selected = [by_idx[i] for i in payload.indices if i in by_idx]
    return {"sections": selected}


class SectionsMergeRequest(BaseModel):
    layout: LayoutDocument
    sections: List[Dict[str, Any]] = Field(..., description="[{index, title?, generated}]")

@router.post("/sections/merge", summary="Merge generated sections back into layout", response_model=LayoutDocument)
def sections_merge(payload: SectionsMergeRequest):
    updated = replace_sections_in_layout(payload.layout, payload.sections)
    return updated
