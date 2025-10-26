import os
from typing import Optional
from ..utils.config_loader import load_settings
SETTINGS = load_settings()

from ..utils.logger import get_logger


logger = get_logger("LLM")

OPENAI_AVAILABLE = False
try:
    import openai
    openai.api_key = SETTINGS.OPENAI_API_KEY
    OPENAI_AVAILABLE = bool(openai.api_key)
except Exception as e:
    logger.warning(f"OpenAI import/config failed: {e}")
    OPENAI_AVAILABLE = False


def call_openai(
    prompt: str,
    max_tokens: int = 256,
    model: str = "text-davinci-003",
    temperature: float = 0.3,
) -> str:
    """
    Call OpenAI Completion API to generate text.
    Raises RuntimeError if OpenAI is not configured.
    """
    if not OPENAI_AVAILABLE:
        raise RuntimeError("OpenAI API key not configured or unavailable.")

    try:
        resp = openai.Completion.create(
            model=model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        text = resp.choices[0].text.strip()
        logger.debug("OpenAI call successful.")
        return text
    except Exception as e:
        logger.exception(f"OpenAI API call failed: {e}")
        raise


def fallback_rewrite_simple(text: str) -> str:
    """
    Deterministic heuristic rewrite for fallback when LLM is unavailable.
    Splits sentences and adds small paraphrases for variation.
    """
    import re

    if not text.strip():
        return text

    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    rewrites = []

    for s in sents:
        words = s.split()
        if len(words) < 6:
            rewrites.append(s)
            continue

        if "for example" in s.lower():
            rewrites.append(s)
        else:
            rewrites.append(f"{s} In particular, it emphasizes {words[0]}.")

    return " ".join(rewrites)


def generate_text(prompt: str, use_openai: bool = True) -> str:
    """
    Generate text using OpenAI if available, otherwise fallback heuristic.
    """
    if not prompt.strip():
        return ""

    try:
        if use_openai and OPENAI_AVAILABLE:
            return call_openai(prompt)
    except Exception:
        logger.warning("OpenAI call failed, using fallback method.")

    return fallback_rewrite_simple(prompt)
