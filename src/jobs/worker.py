# src/jobs/worker.py
import asyncio
from pathlib import Path
from rq import get_current_job

from src.parsers.docx_layout import extract_docx_layout
from src.parsers.pdf_layout import extract_pdf_layout
from src.rag.orchestrator import orchestrate_for_layout
from src.parsers.layout_updater import replace_sections_in_layout
from src.outputs.layout_docx_writer import write_docx_from_layout
from src.utils.logger import get_logger

logger = get_logger("job.worker")

# Absolute project root inside WSL (⚠️ adjust if Windows username changes)
PROJECT_ROOT_WSL = "/mnt/c/Users/jarvi/ai-doc"

# Create output directory once
OUT_DIR = Path("data/outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_uploaded_path(uploaded_path: str) -> str:
    """
    Convert Windows or relative paths to absolute WSL paths.

    Examples:
        'data\\uploads\\file.docx'
            → '/mnt/c/Users/jarvi/ai-doc/data/uploads/file.docx'

        'C:\\Users\\jarvi\\ai-doc\\data\\uploads\\file.docx'
            → '/mnt/c/Users/jarvi/ai-doc/data/uploads/file.docx'
    """
    logger.info(f"🔄 Normalizing uploaded_path: {uploaded_path}")

    # Normalize slashes first
    path_str = uploaded_path.replace("\\", "/").strip()

    # Handle absolute Windows path like C:/Users/...
    if len(path_str) > 2 and path_str[1:3] == ":/":
        drive = path_str[0].lower()
        path_str = f"/mnt/{drive}{path_str[2:]}"
        logger.info(f"➡️ Windows absolute → WSL absolute: {path_str}")

    # Handle relative project paths (e.g. data/uploads/file.docx)
    elif path_str.startswith("data/"):
        path_str = f"{PROJECT_ROOT_WSL}/{path_str}"
        logger.info(f"➡️ Relative → WSL absolute: {path_str}")

    # Handle already absolute WSL paths
    elif path_str.startswith("/mnt/"):
        logger.info(f"➡️ Path already in WSL format: {path_str}")

    else:
        logger.warning(f"⚠️ Unexpected path format. Returning as-is: {path_str}")

    return path_str


def process_transform_job(uploaded_path: str, filename: str, options: dict) -> dict:
    """
    Background job to:
      1. Extract document layout
      2. Generate section content using LLM
      3. Replace sections
      4. Save rebuilt DOCX
    """
    job = get_current_job()
    job_id = job.id if job else "local"

    # Normalize uploaded file path for WSL worker
    uploaded_path = normalize_uploaded_path(uploaded_path)

    async def _run():
        p = Path(uploaded_path)
        suffix = p.suffix.lower()

        if not p.exists():
            raise FileNotFoundError(f"Uploaded file not found: {p}")

        logger.info(f"📄 Processing file: {p} (type={suffix})")

        # STEP 1 — Extract Layout
        if suffix == ".docx":
            layout = extract_docx_layout(str(p))
        elif suffix == ".pdf":
            layout = extract_pdf_layout(str(p))
        else:
            raise ValueError(f"Unsupported file type: {suffix}")

        if job:
            job.meta["status"] = "layout_extracted"
            job.save_meta()

        # STEP 2 — Generate Section Content
        gen = await orchestrate_for_layout(
            layout=layout,
            use_docs=options.get("use_docs", True),
            use_web=options.get("use_web", False),
            top_k=options.get("top_k", 3),
            summarize=options.get("summarize", False),
            expand=options.get("expand", False),
            tone=options.get("tone"),
            max_tokens_per_section=options.get("max_tokens_per_section", 600),
            concurrency=options.get("concurrency", 3),
        )

        if job:
            job.meta["status"] = "sections_generated"
            job.save_meta()

        # STEP 3 — Replace Layout Sections
        updated_layout = replace_sections_in_layout(layout, gen.get("sections", []))

        # STEP 4 — Save Output DOCX
        ts = options.get("timestamp", "")
        out_name = options.get("out_name") or f"rebuilt_transformed_{ts or job_id}.docx"
        out_path = OUT_DIR / out_name

        write_docx_from_layout(updated_layout, str(out_path))
        logger.info(f"✅ Rebuilt document saved at: {out_path}")

        if job:
            job.meta["status"] = "done"
            job.meta["result_file"] = str(out_path)
            job.save_meta()

        return {"result_file": str(out_path)}

    try:
        return asyncio.run(_run())

    except Exception as e:
        logger.exception(f"❌ Job {job_id} failed: {e}")
        if job:
            job.meta["status"] = "failed"
            job.meta["error"] = str(e)
            job.save_meta()
        raise
