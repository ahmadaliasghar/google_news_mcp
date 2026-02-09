from supabase import create_client

from app.core.config import get_settings

_client = None


def get_supabase_client():
    global _client
    if _client is None:
        s = get_settings()
        _client = create_client(
            s.supabase_url,
            s.supabase_service_role_key,
        )
    return _client
