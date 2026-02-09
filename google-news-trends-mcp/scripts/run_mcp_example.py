"""
Example MCP client: connects to the local Google News Trends MCP server with a test JWT,
lists tools, and optionally calls get_top_news.

Prerequisites:
  1. Server running: uvicorn main:app --host 0.0.0.0 --port 8000
  2. Test keys and .env: python scripts/generate_test_keys.py (already done if .env exists)

Run from project root:
  python scripts/run_mcp_example.py
  python scripts/run_mcp_example.py --call-tool   # also call get_top_news
"""
import asyncio
import subprocess
import sys
from pathlib import Path

# Project root = parent of scripts/
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_test_jwt() -> str:
    """Get a fresh test JWT by running generate_test_jwt.py."""
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "generate_test_jwt.py")],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT,
    )
    if result.returncode != 0:
        print("Failed to generate JWT. Run scripts/generate_test_keys.py first.", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)
    return result.stdout.strip()


async def main() -> None:
    from mcp.client.session_group import ClientSessionGroup, StreamableHttpParameters

    base_url = "http://localhost:8000/mcp"
    token = get_test_jwt()
    params = StreamableHttpParameters(
        url=base_url,
        headers={"Authorization": f"Bearer {token}"},
    )

    async with ClientSessionGroup() as group:
        await group.connect_to_server(params)
        tools = group.tools
        print(f"Connected to {base_url}. Tools ({len(tools)}):")
        for name in sorted(tools.keys()):
            print(f"  - {name}")

        if "--call-tool" in sys.argv:
            if "get_top_news" in tools:
                print("\nCalling get_top_news...")
                result = await group.call_tool("get_top_news", arguments={})
                print(result)
            else:
                print("\nget_top_news not found; skipping call_tool.")


if __name__ == "__main__":
    asyncio.run(main())
