#!/usr/bin/env sh
# Acceptance checks per docs/constitution.md §13 and docs/todo.md Phase 7.
# Usage: ./scripts/acceptance.sh [BACKEND_URL]
# Default BACKEND_URL=http://localhost:8000

set -e
BASE="${1:-http://localhost:8000}"

echo "=== Acceptance checks (base: $BASE) ==="

# 1) Health
echo -n "GET /health ... "
code=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/health")
if [ "$code" = "200" ]; then echo "OK ($code)"; else echo "FAIL ($code)"; exit 1; fi

# 2) Chat API without token -> 401/403
echo -n "POST /chat/stream without token ... "
code=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$BASE/chat/stream" -H "Content-Type: application/json" -d '{"message":"Hi"}')
if [ "$code" = "401" ] || [ "$code" = "403" ]; then echo "OK ($code)"; else echo "FAIL (expected 401/403, got $code)"; exit 1; fi

# 3) Conversations list without token -> 401
echo -n "GET /chat/conversations without token ... "
code=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/chat/conversations")
if [ "$code" = "401" ] || [ "$code" = "403" ]; then echo "OK ($code)"; else echo "FAIL (expected 401/403, got $code)"; exit 1; fi

echo ""
echo "Automated checks passed. Manual verification (Phase 7):"
echo "  - Login/signup -> redirect to chat"
echo "  - Send 'Hello' -> response streams incrementally"
echo "  - Ask 'Check Google Trends for AI' -> MCP used, trends in reply"
echo "  - Ask 'Find what Tavily API does' -> Tavily used, summarized answer"
echo "  - Reload page -> chat history still there"
echo "  - User A vs User B -> cannot see each other's chats"
echo "  - docker compose up --build -> frontend, backend, MCP start"
