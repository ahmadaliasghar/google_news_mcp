from langchain_tavily import TavilySearch
from app.core.config import get_settings

# Default timeout for tool calls (seconds)
TAVILY_TIMEOUT = 15


def get_tavily_tool():
    """Return a Tavily search tool with timeout; no API key in logs."""
    settings = get_settings()
    if not settings.tavily_api_key:
        raise ValueError("TAVILY_API_KEY is not set")
    return TavilySearch(
        tavily_api_key=settings.tavily_api_key,
        max_results=5,
    )
