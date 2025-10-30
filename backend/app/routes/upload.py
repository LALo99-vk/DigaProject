from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from typing import List
import uuid
import aiofiles

from fastapi.concurrency import run_in_threadpool
from src.parsers.docx_parser import parse_docx
from src.parsers.pdf_parser import parse_pdf
from backend.app.models.schemas import UploadResponse
from src.utils.logger import get_logger

router = APIRouter()
log = get_logger("api.upload")

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/", response_model=UploadResponse)
@router.post("/documents", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    original_name = (file.filename or "upload").strip()
    suffix = (Path(original_name).suffix or "").lower()

    if suffix not in {".docx", ".pdf"}:
        raise HTTPException(status_code=400, detail="Only .docx or .pdf supported")

    # Generate safe unique filename
    unique_name = f"{uuid.uuid4().hex}{suffix}"
    dest = UPLOAD_DIR / unique_name

    # Save file asynchronously in chunks
    try:
        async with aiofiles.open(dest, "wb") as out_file:
            while chunk := await file.read(1024 * 1024):  # 1MB chunks
                await out_file.write(chunk)
        log.info("Uploaded file '%s' saved as '%s'", original_name, dest)
    except Exception as e:
        log.exception("Failed saving upload")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}") from e
    finally:
        await file.close()

    # Parse file contents
    try:
        if suffix == ".docx":
            parsed = await run_in_threadpool(lambda: parse_docx(dest))
            paragraphs = parsed.get("paragraphs", [])
            text_items: List[str] = [
                (p.get("text") or "").strip() for p in paragraphs if (p.get("text") or "").strip()
            ]
        else:  # .pdf
            parsed = await run_in_threadpool(lambda: parse_pdf(dest))
            text_items = [t.strip() for t in parsed.get("pages", []) if t.strip()]
    except Exception as e:
        log.exception("Parsing failed for %s", dest)
        raise HTTPException(status_code=500, detail=f"Parse failed: {e}") from e

    return UploadResponse(
        filename=unique_name,
        text_items=text_items,
        count=len(text_items)
    )
