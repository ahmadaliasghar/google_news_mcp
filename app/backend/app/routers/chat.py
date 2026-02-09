import json
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse
from app.core.config import get_settings
from app.services.db import (
    create_conversation,
    list_conversations,
    get_conversation,
    update_conversation_title,
    delete_conversation,
    append_message,
    list_messages,
    persist_tool_call,
)
from app.services.agent.react_agent import stream_chat
from app.schemas.chat import StreamRequest, ConversationUpdate

router = APIRouter(prefix="/chat", tags=["chat"])


def _user_id(request: Request) -> str:
    return getattr(request.state, "user_id", None) or ""


def _bearer_token(request: Request) -> str | None:
    """Extract Bearer token from Authorization header for forwarding to MCP."""
    auth = request.headers.get("Authorization") or ""
    if not auth.strip().lower().startswith("bearer "):
        return None
    return auth.split(" ", 1)[1].strip() or None


async def _ensure_conversation(conversation_id: str | None, user_id: str) -> str:
    """Return conversation_id (create if needed)."""
    if conversation_id:
        conv = get_conversation(conversation_id, user_id)
        if conv:
            return conversation_id
    new_conv = create_conversation(user_id=user_id)
    return new_conv["id"]


@router.post("/stream")
async def chat_stream(request: Request, body: StreamRequest):
    """SSE stream: create conversation if needed, run agent, persist messages and tool_calls."""
    print("[chat/stream] 1. Request received")
    user_id = _user_id(request)
    if not user_id:
        print("[chat/stream]    -> 403 Forbidden (no user_id - invalid or missing token)")
        return JSONResponse(status_code=403, content={"detail": "Unauthorized"})
    print(f"[chat/stream] 2. user_id={user_id[:8]}..., message_len={len(body.message or '')}")

    conversation_id = await _ensure_conversation(body.conversation_id, user_id)
    print(f"[chat/stream] 3. conversation_id={conversation_id} (existing={body.conversation_id is not None})")

    settings = get_settings()
    limit = settings.chat_history_limit
    history = list_messages(conversation_id, limit=limit)
    history_for_agent = [{"role": m["role"], "content": m["content"]} for m in history]
    print(f"[chat/stream] 4. Loaded history: {len(history)} messages (limit={limit})")

    # Persist user message
    append_message(conversation_id, user_id, "user", body.message)
    print("[chat/stream] 5. User message persisted")

    # Optionally set conversation title from first user message (if new conv)
    if body.conversation_id is None and body.message:
        title = body.message[:50].strip() or "New chat"
        update_conversation_title(conversation_id, user_id, title)
        print(f"[chat/stream] 6. Set conversation title: {title!r}")
    else:
        print("[chat/stream] 6. Skip title update (existing conv or empty message)")

    tool_calls_to_persist: list[dict] = []

    async def event_generator():
        try:
            # Emit conversation_id immediately so client can sync URL and restore on refresh
            yield {"event": "conversation_created", "data": json.dumps({"conversation_id": conversation_id})}
            print("[chat/stream] 7. Starting event_generator, calling stream_chat(...)")
            full_content = []
            event_count = {"token": 0, "status": 0, "tool_start": 0, "tool_end": 0, "done": 0, "error": 0}
            user_token = _bearer_token(request)
            async for event in stream_chat(
                user_id,
                body.message,
                history_for_agent,
                user_token=user_token,
            ):
                etype = event.get("type", "")
                event_count[etype] = event_count.get(etype, 0) + 1
                if event["type"] == "token":
                    full_content.append(event.get("content", ""))
                    if event_count["token"] <= 3 or event_count["token"] % 50 == 0:
                        print(f"[chat/stream]    event token #{event_count['token']}")
                    yield {"event": "token", "data": json.dumps({"content": event.get("content", "")})}
                elif event["type"] == "status":
                    yield {"event": "status", "data": json.dumps({"status": event.get("status", "")})}
                elif event["type"] == "tool_start":
                    print(f"[chat/stream]    event tool_start: {event.get('tool', '')}")
                    yield {"event": "tool_start", "data": json.dumps({"tool": event.get("tool", "")})}
                elif event["type"] == "tool_end":
                    tool_calls_to_persist.append({
                        "tool_name": event.get("tool", ""),
                        "result_summary": event.get("result_summary", ""),
                    })
                    print(f"[chat/stream]    event tool_end: {event.get('tool', '')}")
                    yield {"event": "tool_end", "data": json.dumps({"tool": event.get("tool", "")})}
                elif event["type"] == "done":
                    content = event.get("content", "") or "".join(full_content)
                    print(f"[chat/stream] 8. event done: persisting assistant message (len={len(content)})")
                    append_message(conversation_id, user_id, "assistant", content)
                    for tc in tool_calls_to_persist:
                        persist_tool_call(
                            conversation_id=conversation_id,
                            tool_name=tc.get("tool_name", ""),
                            result_summary=tc.get("result_summary"),
                        )
                    print(f"[chat/stream] 9. Persisted {len(tool_calls_to_persist)} tool_calls, yielding done")
                    yield {"event": "done", "data": json.dumps({"content": content, "conversation_id": conversation_id})}
                elif event["type"] == "error":
                    print(f"[chat/stream]    event error: {event.get('message', 'Error')}")
                    yield {"event": "error", "data": json.dumps({"message": event.get("message", "Error")})}
            print(f"[chat/stream] 10. Stream finished. Events: {event_count}")
        except Exception as e:
            print(f"[chat/stream] EXCEPTION in event_generator: {e}")
            yield {"event": "error", "data": json.dumps({"message": "Sorry, something went wrong."})}

    print("[chat/stream] Returning EventSourceResponse")
    return EventSourceResponse(event_generator())


@router.get("/conversations")
async def list_user_conversations(request: Request):
    user_id = _user_id(request)
    if not user_id:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    items = list_conversations(user_id)
    return {"conversations": items}


@router.post("/conversations")
async def create_new_conversation(request: Request):
    user_id = _user_id(request)
    if not user_id:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    conv = create_conversation(user_id=user_id)
    return conv


@router.get("/conversations/{conversation_id}")
async def get_one_conversation(request: Request, conversation_id: str):
    user_id = _user_id(request)
    if not user_id:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    conv = get_conversation(conversation_id, user_id)
    if not conv:
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    return conv


@router.patch("/conversations/{conversation_id}")
async def update_conversation(request: Request, conversation_id: str, body: ConversationUpdate):
    user_id = _user_id(request)
    if not user_id:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    updated = update_conversation_title(conversation_id, user_id, body.title)
    if not updated:
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    return updated


@router.delete("/conversations/{conversation_id}")
async def delete_one_conversation(request: Request, conversation_id: str):
    user_id = _user_id(request)
    if not user_id:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    delete_conversation(conversation_id, user_id)
    return {"ok": True}


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(request: Request, conversation_id: str):
    user_id = _user_id(request)
    if not user_id:
        return JSONResponse(status_code=401, content={"detail": "Unauthorized"})
    conv = get_conversation(conversation_id, user_id)
    if not conv:
        return JSONResponse(status_code=404, content={"detail": "Not found"})
    messages = list_messages(conversation_id)
    return {"messages": messages}
