# Dockerfile (shared)
FROM python:3.11-slim-bullseye AS base

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH="/app"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libxml2-dev \
    libxslt-dev \
    libjpeg-dev \
    zlib1g-dev \
    poppler-utils \
    ghostscript \
    curl \
    && rm -rf /var/lib/apt/lists/*

# copy only requirements first for caching
COPY requirements.txt /app/requirements.txt

# upgrade pip + install requirements
RUN python -m pip install --upgrade pip setuptools wheel \
 && pip install -r /app/requirements.txt

# copy app code
COPY backend /app/backend
COPY src /app/src
COPY frontend /app/frontend
COPY docker-compose.yml /app/docker-compose.yml

ENV REDIS_URL="redis://redis:6379/0"

# default for API; overridden in docker-compose for other services
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
