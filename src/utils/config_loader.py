# src/utils/config_loader.py
from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

# Project root and .env file path
_PROJECT_ROOT = Path(__file__).resolve().parents[2]  # .../ai-doc
_ENV_PATH = _PROJECT_ROOT / ".env"

def _load_dotenv_into_environ(env_path: Path) -> None:
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)

@dataclass(frozen=True)
class Settings:
    # App
    APP_ENV: str = "development"

    # Dirs
    DATA_DIR: str = str((_PROJECT_ROOT / "data").as_posix())
    UPLOAD_DIR: str = str((_PROJECT_ROOT / "data" / "uploads").as_posix())
    OUTPUT_DIR: str = str((_PROJECT_ROOT / "data" / "outputs").as_posix())
    CACHE_DIR: str = str((_PROJECT_ROOT / "data" / "cache").as_posix())

    # RAG
    EMBEDDINGS_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    FAISS_INDEX_PATH: str = str((_PROJECT_ROOT / "data" / "cache" / "faiss.index").as_posix())

    # Backend
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # API Keys (optional)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4"
    ANTHROPIC_API_KEY: str = ""
    HUGGINGFACE_API_TOKEN: str = ""
    TAVILY_API_KEY: str = ""

    # Redis / RQ
    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    RQ_QUEUE: str = "default"

    # Misc
    MAX_UPLOAD_MB: int = 100
    PYTHONPATH: str = "/app"

def _coerce_int(val: str, default: int) -> int:
    try:
        return int(val)
    except Exception:
        return default

def load_settings() -> Settings:
    _load_dotenv_into_environ(_ENV_PATH)
    env: Dict[str, str] = os.environ

    return Settings(
        APP_ENV=env.get("APP_ENV", Settings.APP_ENV),
        DATA_DIR=env.get("DATA_DIR", Settings.DATA_DIR),
        UPLOAD_DIR=env.get("UPLOAD_DIR", Settings.UPLOAD_DIR),
        OUTPUT_DIR=env.get("OUTPUT_DIR", Settings.OUTPUT_DIR),
        CACHE_DIR=env.get("CACHE_DIR", Settings.CACHE_DIR),
        EMBEDDINGS_MODEL=env.get("EMBEDDINGS_MODEL", Settings.EMBEDDINGS_MODEL),
        FAISS_INDEX_PATH=env.get("FAISS_INDEX_PATH", Settings.FAISS_INDEX_PATH),
        HOST=env.get("HOST", Settings.HOST),
        PORT=_coerce_int(env.get("PORT", str(Settings.PORT)), Settings.PORT),
        CORS_ORIGINS=env.get("CORS_ORIGINS", Settings.CORS_ORIGINS),
        OPENAI_API_KEY=env.get("OPENAI_API_KEY", Settings.OPENAI_API_KEY),
        OPENAI_MODEL=env.get("OPENAI_MODEL", Settings.OPENAI_MODEL),
        ANTHROPIC_API_KEY=env.get("ANTHROPIC_API_KEY", Settings.ANTHROPIC_API_KEY),
        HUGGINGFACE_API_TOKEN=env.get("HUGGINGFACE_API_TOKEN", Settings.HUGGINGFACE_API_TOKEN),
        TAVILY_API_KEY=env.get("TAVILY_API_KEY", Settings.TAVILY_API_KEY),
        REDIS_HOST=env.get("REDIS_HOST", Settings.REDIS_HOST),
        REDIS_PORT=_coerce_int(env.get("REDIS_PORT", str(Settings.REDIS_PORT)), Settings.REDIS_PORT),
        REDIS_URL=env.get("REDIS_URL", Settings.REDIS_URL),
        RQ_QUEUE=env.get("RQ_QUEUE", Settings.RQ_QUEUE),
        MAX_UPLOAD_MB=_coerce_int(env.get("MAX_UPLOAD_MB", str(Settings.MAX_UPLOAD_MB)), Settings.MAX_UPLOAD_MB),
        PYTHONPATH=env.get("PYTHONPATH", Settings.PYTHONPATH),
    )
