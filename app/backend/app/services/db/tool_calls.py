from app.core.supabase import get_supabase_client


def persist_tool_call(
    conversation_id: str,
    tool_name: str,
    args_summary: str | None = None,
    result_summary: str | None = None,
    message_id: str | None = None,
) -> dict:
    supabase = get_supabase_client()
    row = {
        "conversation_id": conversation_id,
        "tool_name": tool_name,
        "args_summary": (args_summary or "")[:2000] if args_summary else None,
        "result_summary": (result_summary or "")[:2000] if result_summary else None,
    }
    if message_id:
        row["message_id"] = message_id
    r = supabase.table("tool_calls").insert(row).execute()
    if not r.data or len(r.data) == 0:
        raise RuntimeError("Failed to insert tool_call")
    return r.data[0]
