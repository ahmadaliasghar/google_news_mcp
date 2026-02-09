from app.core.supabase import get_supabase_client


def append_message(conversation_id: str, user_id: str, role: str, content: str, message_id: str | None = None) -> dict:
    supabase = get_supabase_client()
    row = {
        "conversation_id": conversation_id,
        "user_id": user_id,
        "role": role,
        "content": content,
    }
    if message_id:
        row["id"] = message_id
    r = supabase.table("messages").insert(row).execute()
    if not r.data or len(r.data) == 0:
        raise RuntimeError("Failed to insert message")
    return r.data[0]


def list_messages(conversation_id: str, limit: int | None = None) -> list[dict]:
    supabase = get_supabase_client()
    q = supabase.table("messages").select("*").eq("conversation_id", conversation_id).order("created_at", desc=False)
    if limit is not None:
        q = q.limit(limit)
    r = q.execute()
    return r.data or []
