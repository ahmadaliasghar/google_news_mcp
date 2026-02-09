from uuid import UUID

from app.core.supabase import get_supabase_client


def create_conversation(user_id: str, title: str = "New chat") -> dict:
    supabase = get_supabase_client()
    r = supabase.table("conversations").insert({
        "user_id": user_id,
        "title": title,
    }).execute()
    if not r.data or len(r.data) == 0:
        raise RuntimeError("Failed to create conversation")
    return r.data[0]


def list_conversations(user_id: str) -> list[dict]:
    supabase = get_supabase_client()
    r = supabase.table("conversations").select("*").eq("user_id", user_id).order("updated_at", desc=True).execute()
    return r.data or []


def get_conversation(conversation_id: str, user_id: str) -> dict | None:
    supabase = get_supabase_client()
    r = supabase.table("conversations").select("*").eq("id", conversation_id).eq("user_id", user_id).execute()
    if not r.data or len(r.data) == 0:
        return None
    return r.data[0]


def update_conversation_title(conversation_id: str, user_id: str, title: str) -> dict | None:
    supabase = get_supabase_client()
    from datetime import datetime, timezone
    r = supabase.table("conversations").update({
        "title": title,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", conversation_id).eq("user_id", user_id).execute()
    if not r.data or len(r.data) == 0:
        return None
    return r.data[0]


def delete_conversation(conversation_id: str, user_id: str) -> bool:
    supabase = get_supabase_client()
    r = supabase.table("conversations").delete().eq("id", conversation_id).eq("user_id", user_id).execute()
    return True
