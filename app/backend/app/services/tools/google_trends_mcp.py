"""
Google Trends MCP tools via langchain-mcp-adapters.
Connects to GOOGLE_TRENDS_MCP_URL with optional Bearer token.
Handles MCP unreachable/timeout with friendly user-facing behavior.
"""
import asyncio
import structlog
from app.core.config import get_settings

logger = structlog.get_logger()

MCP_TIMEOUT = 30


async def get_mcp_tools(user_token: str | None = None):
    """
    Return LangChain tools from the Google Trends MCP server.
    Uses the logged-in user's Supabase token when provided; otherwise falls back to MCP_JWT_TOKEN (e.g. dev).
    On timeout or connection error, returns empty list (agent can still use Tavily).
    """
    settings = get_settings()
    url = f"{settings.google_trends_mcp_url.rstrip('/')}/mcp"
    headers = {}
    token = user_token or settings.mcp_jwt_token
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient
    except ImportError:
        logger.warning("langchain_mcp_adapters not installed; MCP tools unavailable")
        return []

    connection = {
        "url": url,
        "transport": "http",
        "timeout": 25.0,
    }
    if headers:
        connection["headers"] = headers

    try:
        client = MultiServerMCPClient({
            "google-trends": connection,
        })
        tools = await asyncio.wait_for(client.get_tools(), timeout=MCP_TIMEOUT)
        return list(tools) if tools else []
    except asyncio.TimeoutError:
        logger.warning("mcp_tools_timeout", url=url)
        return []
    except Exception as e:
        logger.warning("mcp_tools_error", url=url, error=str(e))
        return []
