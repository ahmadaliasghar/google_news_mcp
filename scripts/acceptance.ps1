# Acceptance checks per docs/constitution.md §13 and docs/todo.md Phase 7.
# Usage: .\scripts\acceptance.ps1 [-BaseUrl "http://localhost:8000"]

param([string]$BaseUrl = "http://localhost:8000")

$ErrorActionPreference = "Stop"
Write-Host "=== Acceptance checks (base: $BaseUrl) ===" -ForegroundColor Cyan

# 1) Health
Write-Host "GET /health ... " -NoNewline
try {
    $r = Invoke-WebRequest -Uri "$BaseUrl/health" -UseBasicParsing -TimeoutSec 5
    if ($r.StatusCode -eq 200) { Write-Host "OK (200)" -ForegroundColor Green } else { Write-Host "FAIL ($($r.StatusCode))" -ForegroundColor Red; exit 1 }
} catch {
    Write-Host "FAIL ($_)" -ForegroundColor Red
    exit 1
}

# 2) Chat without token -> 401/403
Write-Host "POST /chat/stream without token ... " -NoNewline
try {
    $r = Invoke-WebRequest -Uri "$BaseUrl/chat/stream" -Method POST -ContentType "application/json" -Body '{"message":"Hi"}' -UseBasicParsing -TimeoutSec 5 -SkipHttpErrorCheck
    if ($r.StatusCode -in 401, 403) { Write-Host "OK ($($r.StatusCode))" -ForegroundColor Green } else { Write-Host "FAIL (expected 401/403, got $($r.StatusCode))" -ForegroundColor Red; exit 1 }
} catch {
    if ($_.Exception.Response.StatusCode.value__ -in 401, 403) { Write-Host "OK" -ForegroundColor Green } else { Write-Host "FAIL ($_)" -ForegroundColor Red; exit 1 }
}

# 3) Conversations without token -> 401
Write-Host "GET /chat/conversations without token ... " -NoNewline
try {
    $r = Invoke-WebRequest -Uri "$BaseUrl/chat/conversations" -UseBasicParsing -TimeoutSec 5 -SkipHttpErrorCheck
    if ($r.StatusCode -in 401, 403) { Write-Host "OK ($($r.StatusCode))" -ForegroundColor Green } else { Write-Host "FAIL (expected 401/403, got $($r.StatusCode))" -ForegroundColor Red; exit 1 }
} catch {
    if ($_.Exception.Response.StatusCode.value__ -in 401, 403) { Write-Host "OK" -ForegroundColor Green } else { Write-Host "FAIL ($_)" -ForegroundColor Red; exit 1 }
}

Write-Host ""
Write-Host "Automated checks passed. Manual verification (Phase 7):" -ForegroundColor Cyan
Write-Host "  - Login/signup -> redirect to chat"
Write-Host "  - Send 'Hello' -> response streams incrementally"
Write-Host "  - Ask 'Check Google Trends for AI' -> MCP used, trends in reply"
Write-Host "  - Ask 'Find what Tavily API does' -> Tavily used, summarized answer"
Write-Host "  - Reload page -> chat history still there"
Write-Host "  - User A vs User B -> cannot see each other's chats"
Write-Host "  - docker compose up --build -> frontend, backend, MCP start"
