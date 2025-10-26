# src/rag/llm_providers.py
from src.utils.config_loader import load_settings

settings = load_settings()
OPENAI_API_KEY = settings.OPENAI_API_KEY
DEFAULT_MODEL = getattr(settings, "OPENAI_MODEL", "gpt-4")

import os
import re
import logging
from typing import Optional
from time import sleep
import asyncio

# -----------------------------
# Logger setup
# -----------------------------
def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger

logger = get_logger("llm_providers")

# -----------------------------
# OpenAI API initialization
# -----------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4")

try:
    from openai import OpenAI, AsyncOpenAI
    if OPENAI_API_KEY:
        sync_client = OpenAI(api_key=OPENAI_API_KEY)
        async_client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        logger.info(f"✅ OpenAI initialized with model {DEFAULT_MODEL}.")
    else:
        sync_client, async_client = None, None
        logger.warning("⚠️ OPENAI_API_KEY not set. Falling back to rewrite.")
except ImportError:
    sync_client, async_client = None, None
    logger.warning("⚠️ openai package not installed. Run `pip install openai`.")

# -----------------------------
# Fallback paraphrasing
# -----------------------------
try:
    import nltk
    from nltk.corpus import wordnet
    nltk.download("punkt", quiet=True)
    nltk.download("wordnet", quiet=True)
except ImportError:
    logger.warning("⚠️ nltk not installed. Fallback will be basic.")
    nltk = None


def fallback_rewrite(text: str) -> str:
    """Simple rule-based rewrite if no LLM available."""
    if not text.strip():
        return text

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    rewritten = []

    for s in sentences:
        words = s.split()
        new_words = []
        for word in words:
            if nltk and len(word) > 3:
                syns = wordnet.synsets(word)
                if syns:
                    lemma = syns[0].lemmas()[0].name()
                    if lemma.lower() != word.lower():
                        word = lemma.replace("_", " ")
            new_words.append(word)
        rewritten.append(" ".join(new_words))

    return " ".join(rewritten)


# -----------------------------
# Synchronous GPT-4 call
# -----------------------------
def call_openai(
    prompt: str,
    max_tokens: int = 1000,
    model: str = None,
    retries: int = 3,
    delay: float = 2.0,
) -> str:
    """Call OpenAI GPT-4 (sync) with retries."""
    model = model or DEFAULT_MODEL

    if not sync_client:
        logger.warning("⚠️ OpenAI unavailable. Using fallback rewrite.")
        return fallback_rewrite(prompt)

    for attempt in range(1, retries + 1):
        try:
            resp = sync_client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.7,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            logger.error("OpenAI GPT-4 call failed (%d/%d): %s", attempt, retries, e)
            sleep(delay)

    logger.warning("All GPT-4 retries failed. Using fallback rewrite.")
    return fallback_rewrite(prompt)


# -----------------------------
# Asynchronous GPT-4 call
# -----------------------------
async def call_openai_async(
    prompt: str,
    max_tokens: int = 1000,
    model: str = None,
    retries: int = 3,
    delay: float = 2.0,
) -> str:
    """Call OpenAI GPT-4 asynchronously with retries."""
    model = model or DEFAULT_MODEL

    if not async_client:
        logger.warning("⚠️ OpenAI unavailable. Using fallback rewrite.")
        return fallback_rewrite(prompt)

    for attempt in range(1, retries + 1):
        try:
            resp = await async_client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.7,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            logger.error("Async GPT-4 call failed (%d/%d): %s", attempt, retries, e)
            await asyncio.sleep(delay)

    logger.warning("All async GPT-4 retries failed. Using fallback rewrite.")
    return fallback_rewrite(prompt)


# -----------------------------
# Quick test
# -----------------------------
if __name__ == "__main__":
    print(call_openai("Say hello from sync!", max_tokens=50))

    async def test():
        res = await call_openai_async("Say hello from async!", max_tokens=50)
        print(res)

    asyncio.run(test())
