import os
import time
from datetime import datetime
from typing import Dict, Any
from src.rag.orchestrator import orchestrate_generation
from src.outputs import docx_writer, pdf_writer, txt_writer
from src.utils.logger import get_logger

logger = get_logger("transformer")

VALID_FORMATS = {"docx", "pdf", "txt"}
OUTPUT_DIR = "data/outputs"


async def transform_document(
    query: str,
    format: str = "docx",
    use_docs: bool = True,
    use_web: bool = False,
    top_k: int = 3,
    summarize: bool = False,
    expand: bool = False,
    tone: str = None,
    add_images: bool = False,
    add_tables: bool = False,
) -> Dict[str, Any]:
    """
    Run RAG+LLM pipeline and save output as DOCX/PDF/TXT.
    """

    if format not in VALID_FORMATS:
        raise ValueError(f"Unsupported format: {format}. Choose from {VALID_FORMATS}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    start_time = time.time()

    # Call orchestrator
    try:
        result = await orchestrate_generation(
            query=query,
            use_docs=use_docs,
            use_web=use_web,
            top_k=top_k,
            summarize=summarize,
            expand=expand,
            tone=tone,
            max_tokens=800,
        )
    except Exception as e:
        logger.error("Generation failed: %s", e, exc_info=True)
        raise RuntimeError(f"Pipeline failed: {e}")

    generated = result.get("generated", "").strip()
    raw_sources = result.get("sources", {})

    if not generated:
        logger.warning("No content generated for query: %s", query)
        raise ValueError("Empty content generated. Try refining the query.")

    # ✅ Normalize sources into a flat list of strings
    source_list = []
    if isinstance(raw_sources, dict):
        if "docs" in raw_sources:
            source_list.extend([str(d) for d in raw_sources["docs"]])
        if "web" in raw_sources:
            source_list.extend(
                [r.get("title", "Web Result") for r in raw_sources["web"]]
            )
    elif isinstance(raw_sources, list):
        source_list = [str(s) for s in raw_sources]
    elif raw_sources:
        source_list = [str(raw_sources)]

    # Build output file path
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"generated_{ts}.{format}"
    path = os.path.join(OUTPUT_DIR, filename)

    try:
        if format == "docx":
            docx_writer.save_docx(generated, path)
        elif format == "pdf":
            pdf_writer.save_pdf(generated, path)
        else:
            txt_writer.save_txt(generated, path)
    except Exception as e:
        logger.error("Failed writing %s file: %s", format, e, exc_info=True)
        raise RuntimeError(f"Failed writing {format} file: {e}")

    elapsed = round(time.time() - start_time, 2)

    return {
        "filename": filename,
        "path": path,
        "metadata": {
            "sources": source_list,
            "stats": {
                "timestamp": ts,
                "length_chars": len(generated),
                "num_sources": len(source_list),
                "time_taken_sec": elapsed,
            },
        },
    }
