import time
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from app.core.config import get_settings


class InMemoryRateLimitMiddleware(BaseHTTPMiddleware):
    """
    Per-user or per-IP rate limiting. Returns 429 with Retry-After when exceeded.
    In-memory store; for production consider Redis.
    """

    def __init__(self, app, key_fn=None):
        super().__init__(app)
        self.key_fn = key_fn or (lambda r: getattr(r.state, "user_id", None) or r.client.host if r.client else "unknown")
        self.window: dict[str, list[float]] = defaultdict(list)
        self.window_ttl = 60  # 1 minute

    def _clean_old(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_ttl
        self.window[key] = [t for t in self.window[key] if t > cutoff]

    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip rate limit for public paths
        path = request.url.path.rstrip("/") or "/"
        if path in {"/health", "/health/ready", "/docs", "/openapi.json", "/redoc"}:
            return await call_next(request)

        try:
            limit = get_settings().rate_limit_per_minute
        except Exception:
            limit = 60

        key = self.key_fn(request)
        self._clean_old(key)
        now = time.monotonic()
        if len(self.window[key]) >= limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests"},
                headers={"Retry-After": "60"},
            )
        self.window[key].append(now)
        return await call_next(request)
