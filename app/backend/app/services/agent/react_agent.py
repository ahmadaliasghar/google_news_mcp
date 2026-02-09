"""
ReAct agent with Tavily + Google Trends MCP tools.
Streams tokens and tool activity; enforces step and timeout limits.
"""
import asyncio
import structlog
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from app.core.config import get_settings
from app.services.tools.tavily import get_tavily_tool
from app.services.tools.google_trends_mcp import get_mcp_tools

logger = structlog.get_logger()

SYSTEM_PROMPT = """You are a helpful assistant with access to web search and to Google News/Trends tools.

- Use **web search** (Tavily) for general web queries, definitions, or when the user asks about something that is not specifically about news or trends (e.g. "What is SSE streaming?", "What does the Tavily API do?").
- Use **Google News/Trends** tools only when the user explicitly asks for news, trending topics, or Google Trends (e.g. "Check Google Trends for X", "What's in the news about Y?", "Get top news").
- Do not call the trends/news tools for general knowledge questions. Prefer web search or your own reasoning when appropriate.
- Summarize tool results clearly for the user. Do not expose raw API payloads."""

RECURSION_LIMIT = 15

# Keywords that suggest the user wants a summary (so we show "Summarizing…" instead of "Responding…")
_SUMMARY_KEYWORDS = ("summarize", "summarise", "summary", "sum up", "summarizing", "summarising")


def _user_wants_summary(user_message: str) -> bool:
    """True if the user's message suggests they want a summary (e.g. 'summarize this para')."""
    if not (user_message or user_message.strip()):
        return False
    lower = user_message.lower().strip()
    return any(kw in lower for kw in _SUMMARY_KEYWORDS)


def _get_llm():
    settings = get_settings()
    if settings.openai_api_key:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.openai_api_key,
            temperature=0,
        )
    if settings.anthropic_api_key:
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            api_key=settings.anthropic_api_key,
            temperature=0,
        )
    raise ValueError("Set OPENAI_API_KEY or ANTHROPIC_API_KEY")


async def _get_all_tools(user_token: str | None = None):
    tavily = get_tavily_tool()
    mcp_tools = await get_mcp_tools(user_token=user_token)
    return [tavily] + mcp_tools


def _messages_from_history(history: list[dict]) -> list[BaseMessage]:
    out = []
    for m in history:
        role = m.get("role")
        content = m.get("content") or ""
        if role == "user":
            out.append(HumanMessage(content=content))
        elif role == "assistant":
            out.append(AIMessage(content=content))
    return out


async def stream_chat(
    user_id: str,
    user_message: str,
    history_messages: list[dict],
    *,
    user_token: str | None = None,
    on_tool_start: callable = None,
    on_tool_end: callable = None,
):
    """
    Run the ReAct agent and stream events. Yields dicts: {type: "token"|"tool_start"|"tool_end"|"done"|"error", ...}.
    Returns (full_assistant_content, tool_calls_list) after yielding "done".
    """
    from langgraph.prebuilt import create_react_agent

    print("[stream_chat] 1. Entry: user_id=%s, history_len=%d" % (user_id[:8] + "..." if len(user_id) > 8 else user_id, len(history_messages)))

    print("[stream_chat] 2. Getting LLM...")
    llm = _get_llm()
    print("[stream_chat]    LLM ready (%s)" % type(llm).__name__)

    print("[stream_chat] 3. Getting tools (Tavily + MCP)...")
    tools = await _get_all_tools(user_token=user_token)
    if not tools:
        print("[stream_chat]    ERROR: No tools available")
        raise RuntimeError("No tools available (Tavily and MCP may be misconfigured)")
    print("[stream_chat]    Loaded %d tools: %s" % (len(tools), [getattr(t, "name", str(t)) for t in tools]))

    print("[stream_chat] 4. Binding tools to LLM and creating ReAct graph...")
    llm_with_tools = llm.bind_tools(tools)
    graph = create_react_agent(
        llm_with_tools,
        tools=tools,
        prompt=SYSTEM_PROMPT,
    )
    print("[stream_chat]    Graph created")

    messages = _messages_from_history(history_messages) + [HumanMessage(content=user_message)]
    inputs = {"messages": messages}
    config = {"configurable": {}, "recursion_limit": RECURSION_LIMIT}
    full_content: list[str] = []
    last_tool_name: str | None = None  # for pairing tool_end with result
    token_count = 0
    had_tool_end = False
    last_status: str | None = None  # "thinking" | "summarizing" | None (tool active)

    try:
        print("[stream_chat] 5. Starting graph.astream (stream_mode=messages)...")
        # Show "Thinking…" immediately so the UI never shows a generic "Running" before the first event
        yield {"type": "status", "status": "thinking"}
        last_status = "thinking"
        async for msg, metadata in graph.astream(inputs, config, stream_mode="messages"):
            node = metadata.get("langgraph_node", "")
            # Token stream from agent
            if getattr(msg, "content", None) and node == "agent":
                # Emit status: "thinking" before any tool; after tools use "summarizing" only if user asked for a summary, else "responding"
                if had_tool_end:
                    new_status = "summarizing" if _user_wants_summary(user_message) else "responding"
                else:
                    new_status = "thinking"
                if new_status != last_status:
                    last_status = new_status
                    yield {"type": "status", "status": new_status}
                full_content.append(msg.content)
                token_count += 1
                if token_count <= 2 or token_count % 25 == 0:
                    print("[stream_chat]    token #%d (node=%s)" % (token_count, node))
                yield {"type": "token", "content": msg.content}
            # Tool calls from agent (AIMessageChunk with tool_calls)
            if hasattr(msg, "tool_calls") and msg.tool_calls and node == "agent":
                if last_status is not None:
                    last_status = None
                    yield {"type": "status", "status": ""}
                for tc in msg.tool_calls:
                    name = tc.get("name", "tool") if isinstance(tc, dict) else getattr(tc, "name", "tool")
                    print("[stream_chat]    tool_start: %s" % name)
                    if on_tool_start:
                        on_tool_start(name)
                    yield {"type": "tool_start", "tool": name}
            # Tool message = tool finished (tools node streams ToolMessage)
            if node == "tools" or (getattr(msg, "type", "") == "tool" or getattr(msg, "name", None)):
                had_tool_end = True
                tool_name = getattr(msg, "name", None) or "tool"
                content = getattr(msg, "content", "") or ""
                print("[stream_chat]    tool_end: %s (result_len=%d)" % (tool_name, len(content)))
                if on_tool_end:
                    on_tool_end(tool_name)
                yield {"type": "tool_end", "tool": tool_name, "result_summary": content[:2000]}

        final_content = "".join(full_content)
        print("[stream_chat] 6. Stream complete: total tokens=%d, yielding done" % token_count)
        yield {"type": "done", "content": final_content}
    except Exception as e:
        print("[stream_chat] EXCEPTION: %s" % e)
        logger.exception("agent_stream_error", error=str(e))
        yield {"type": "error", "message": "Sorry, I ran into an issue. Please try again."}
        raise
