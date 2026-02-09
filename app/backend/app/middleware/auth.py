import httpx
import structlog.contextvars
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import get_settings

logger = structlog.get_logger()


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Validate Supabase JWT on requests that require auth.
    Uses Supabase Auth API GET /user to verify token.
    Skip validation for public paths (health, etc.).
    """

    PUBLIC_PATHS = {"/health", "/health/ready", "/docs", "/openapi.json", "/redoc"}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path.rstrip("/") or "/"
        if path in self.PUBLIC_PATHS or path.startswith("/health"):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.lower().startswith("bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing or invalid Authorization header"},
            )
        token = auth_header[7:].strip()
        if not token:
            return JSONResponse(status_code=401, content={"detail": "Missing token"})

        try:
            settings = get_settings()
            url = f"{settings.supabase_url.rstrip('/')}/auth/v1/user"
            async with httpx.AsyncClient() as client:
                r = await client.get(
                    url,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "apikey": settings.supabase_service_role_key,
                    },
                    timeout=5.0,
                )
            # Token present but invalid/expired -> 403 Forbidden
            if r.status_code != 200:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Invalid or expired token"},
                )
            data = r.json()
            user_id = data.get("id")
            if not user_id:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Invalid token"},
                )
            request.state.user_id = str(user_id)
            structlog.contextvars.bind_contextvars(user_id=user_id)
        except Exception as e:
            logger.warning("auth_failed", error=str(e))
            return JSONResponse(
                status_code=403,
                content={"detail": "Access denied"},
            )

        return await call_next(request)
