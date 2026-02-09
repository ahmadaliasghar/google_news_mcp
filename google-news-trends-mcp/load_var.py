
import os
from dotenv import load_dotenv

load_dotenv()


def _supabase_auth_base(supabase_url: str) -> str:
    """Supabase Auth base URL (issuer) from project URL."""
    base = (supabase_url or "").rstrip("/")
    if not base:
        return ""
    return f"{base}/auth/v1"


class LoadVar:
    def __init__(self):
        supabase_url = (os.getenv("SUPABASE_URL") or "").strip().rstrip("/")
        auth_base = _supabase_auth_base(supabase_url) if supabase_url else ""

        # When SUPABASE_URL is set, use Supabase issuer/JWKS/audience for user token validation
        if auth_base:
            self._MCP_JWT_ISSUER = os.getenv("MCP_JWT_ISSUER") or auth_base
            self._MCP_JWT_JWKS_URL = os.getenv("MCP_JWT_JWKS_URL") or f"{auth_base}/.well-known/jwks.json"
            self._MCP_JWT_AUDIENCE = os.getenv("MCP_JWT_AUDIENCE", "authenticated")
            default_algorithms = "RS256,ES256"
        else:
            self._MCP_JWT_ISSUER = os.getenv("MCP_JWT_ISSUER", "")
            self._MCP_JWT_JWKS_URL = os.getenv("MCP_JWT_JWKS_URL", "")
            self._MCP_JWT_AUDIENCE = os.getenv("MCP_JWT_AUDIENCE", "clickup-mcp")
            default_algorithms = "RS256"

        self._MCP_JWT_PUBLIC_KEY = os.getenv("MCP_JWT_PUBLIC_KEY", "")
        self._MCP_JWT_REQUIRED_SCOPE = os.getenv("MCP_JWT_REQUIRED_SCOPE")
        _alg_str = os.getenv("MCP_JWT_ALGORITHMS", default_algorithms)
        self._MCP_JWT_ALGORITHMS = [a.strip() for a in _alg_str.split(",") if a.strip()] or ["RS256"]


load_var = LoadVar()