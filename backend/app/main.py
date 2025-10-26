# backend/app/main.py
import time
import uuid
import redis
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from starlette.status import HTTP_422_UNPROCESSABLE_ENTITY, HTTP_500_INTERNAL_SERVER_ERROR

from backend.app.routes import upload, rag, generate, transform, layout
from src.utils.config_loader import load_settings
from src.utils.logger import get_logger

# ---- Load configuration ----
settings = load_settings()
logger = get_logger("api")

# ---- Initialize app ----
app = FastAPI(
    title="AI Document Transformer API",
    version="0.2.0",
    description=(
        "Backend service for AI Document Transformer. "
        "Handles uploads, RAG retrieval, layout extraction/rebuild, and text generation."
    ),
    docs_url="/docs",
    openapi_url="/openapi.json",
)

# ---- CORS Configuration ----
# In production, add your domain here (e.g., https://ai-doc.company.com)
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

extra_origins = [o.strip() for o in (settings.CORS_ORIGINS or "").split(",") if o.strip()]
for o in extra_origins:
    if o not in allowed_origins:
        allowed_origins.append(o)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("✅ CORS enabled for origins: %s", allowed_origins)

# ---- Logging middleware ----
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    request_id = str(uuid.uuid4())
    request.state.id = request_id
    client_host = request.client.host if request.client else "unknown"

    logger.info("➡️ [%s] %s %s from %s", request_id, request.method, request.url.path, client_host)

    response = None
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        logger.exception("❌ [%s] Unhandled exception: %s", request_id, e)
        raise e
    finally:
        process_time = (time.time() - start_time) * 1000
        status_code = getattr(response, "status_code", 500)
        logger.info(
            "⬅️ [%s] %s %s -> %d in %.2fms",
            request_id,
            request.method,
            request.url.path,
            status_code,
            process_time,
        )

# ---- Register routes ----
app.include_router(upload.router, prefix="/upload", tags=["upload"])
app.include_router(rag.router, prefix="/rag", tags=["rag"])
app.include_router(generate.router, prefix="/generate", tags=["generate"])
app.include_router(transform.router, prefix="/transform", tags=["transform"])
app.include_router(layout.router, prefix="/layout", tags=["layout"])

# ---- Health Check ----
@app.get("/health", tags=["health"])
async def health_check():
    """Lightweight health endpoint for frontend/backend monitoring."""
    redis_status = "unavailable"
    try:
        r = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0, socket_connect_timeout=1)
        r.ping()
        redis_status = "ok"
    except Exception:
        pass

    return {
        "status": "ok",
        "environment": settings.APP_ENV or "development",
        "version": app.version,
        "openai_api_key": "set" if settings.OPENAI_API_KEY else "not set",
        "redis": redis_status,
    }

# ---- Default route redirect (optional) ----
@app.get("/", include_in_schema=False)
async def root_redirect():
    """Redirect root to API docs."""
    return JSONResponse({"message": "AI Document Transformer API is running.", "docs": "/docs"})

# ---- Validation error handler ----
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning("Validation error @ %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Invalid request", "errors": exc.errors()},
    )

# ---- Global exception handler ----
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error @ %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )

# ---- Startup event ----
@app.on_event("startup")
async def on_startup():
    logger.info("🚀 API starting (env=%s, ver=%s)", settings.APP_ENV, app.version)

    if not (settings.OPENAI_API_KEY or "").strip():
        logger.warning("⚠️ OPENAI_API_KEY not set – generation will fallback or fail.")

    try:
        r = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0)
        r.ping()
        logger.info("✅ Redis connection successful")
    except Exception:
        logger.warning("⚠️ Redis connection failed – background tasks may not work until fixed.")
