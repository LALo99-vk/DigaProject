import asyncio
import time
from typing import List, Dict, Optional
from tavily import TavilyClient
from src.utils.logger import get_logger
from src.utils.config_loader import load_settings

logger = get_logger("tavily_search")

# Load settings
settings = load_settings()
TAVILY_API_KEY = settings.TAVILY_API_KEY

# Initialize Tavily client
_client: Optional[TavilyClient] = None
if TAVILY_API_KEY:
    try:
        _client = TavilyClient(api_key=TAVILY_API_KEY)
        logger.info("✅ Tavily API client initialized successfully.")
    except Exception as e:
        logger.error(f"❌ Failed to initialize Tavily client: {e}")
else:
    logger.warning("⚠️ No TAVILY_API_KEY found. Using fallback mode.")

# Simple in-memory cache
_CACHE: Dict[str, List[Dict[str, str]]] = {}


async def tavily_search(
    query: str,
    count: int = 5,
    retries: int = 3,
    delay: float = 1.0,
    timeout: float = 10.0,
) -> List[Dict[str, str]]:
    """
    Perform an async Tavily search and return structured results.
    Includes retries, timeout, and caching.
    """
    # Check cache first
    if query in _CACHE:
        logger.info("✅ Returning cached result for query: '%s'", query)
        return _CACHE[query]

    # Fallback if no client
    if not _client:
        logger.warning("⚠️ Tavily client unavailable. Returning fallback result.")
        fallback = [{"title": "Fallback", "content": f"No Tavily API key. Simulated search for '{query}'"}]
        _CACHE[query] = fallback
        return fallback

    loop = asyncio.get_event_loop()

    for attempt in range(1, retries + 1):
        try:
            # Run search in a thread executor (sync API call → async safe)
            response = await asyncio.wait_for(
                loop.run_in_executor(None, lambda: _client.search(query, max_results=count)),
                timeout=timeout,
            )

            results = response.get("results", [])
            structured_results = [
                {
                    "title": r.get("title", "No Title").strip(),
                    "content": r.get("content", "").strip(),
                }
                for r in results
                if r.get("content")
            ]

            if not structured_results:
                logger.info("No results found for query: '%s'", query)

            # Cache and return
            _CACHE[query] = structured_results
            return structured_results

        except asyncio.TimeoutError:
            logger.error("⏱️ Tavily search timed out for query '%s'", query)
        except Exception as e:
            logger.error("❌ Tavily search attempt %d failed for query '%s': %s", attempt, query, e)

        if attempt < retries:
            logger.info("Retrying in %.1f seconds...", delay)
            await asyncio.sleep(delay)
        else:
            logger.error("Max retries reached for query '%s'. Returning empty result.", query)
            _CACHE[query] = []
            return []
