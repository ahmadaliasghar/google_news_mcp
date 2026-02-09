import httpx
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    """Liveness: always 200 if the process is up."""
    return {"status": "ok"}


@router.get("/health/ready")
async def health_ready():
    """
    Readiness: 200 if Supabase and MCP are reachable, else 503.
    """
    settings = get_settings()
    failures = []

    # Supabase
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(
                f"{settings.supabase_url.rstrip('/')}/rest/v1/",
                headers={"apikey": settings.supabase_service_role_key},
                timeout=3.0,
            )
            if r.status_code >= 500:
                failures.append("supabase")
    except Exception:
        failures.append("supabase")

    # MCP
    try:
        mcp_health = f"{settings.google_trends_mcp_url.rstrip('/')}/healthz"
        async with httpx.AsyncClient() as client:
            r = await client.get(mcp_health, timeout=3.0)
            if r.status_code != 200:
                failures.append("mcp")
    except Exception:
        failures.append("mcp")

    if failures:
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "unavailable": failures},
        )
    return {"status": "ok"}
