# Google News Trends Chat

LangChain ReAct chatbot with **Google Trends MCP**, **Tavily** search, **Supabase** auth and chat memory, **FastAPI** backend, and **React + TypeScript** frontend.

## Prerequisites

- Node 20+, Python 3.11+, Docker (optional)
- Supabase project (auth + DB)
- Tavily API key, OpenAI or Anthropic API key
- Run [docs/supabase_schema.sql](docs/supabase_schema.sql) in Supabase SQL Editor to create tables and RLS

## Environment

- Copy [.env.example](.env.example) to `.env` and fill values.
- Backend: `app/backend/.env` (see [app/backend/.env.example](app/backend/.env.example)).
- Frontend: `app/frontend/.env` (see [app/frontend/.env.example](app/frontend/.env.example)). Use `VITE_` prefix.

Backend needs: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `TAVILY_API_KEY`, `GOOGLE_TRENDS_MCP_URL`, `OPENAI_API_KEY` (or `ANTHROPIC_API_KEY`), optional `MCP_JWT_TOKEN` for MCP auth.

## Local development

1. **Google Trends MCP** (required for trends tools):
   ```bash
   cd google-news-trends-mcp
   pip install -e .
   uvicorn main:app --host 0.0.0.0 --port 8080
   ```
   For JWT auth, run `python scripts/generate_test_keys.py` then `python scripts/generate_test_jwt.py` and set `MCP_JWT_TOKEN` in backend `.env`.

2. **Backend**:
   ```bash
   cd app/backend
   pip install -r requirements.txt
   python run.py
   ```
   Uses `PORT` from `.env` (default 8000). If you get **WinError 10013** on Windows, set `PORT=8001` in `app/backend/.env` and `VITE_API_URL=http://localhost:8001` in `app/frontend/.env`.

3. **Frontend**:
   ```bash
   cd app/frontend
   npm install
   npm run dev
   ```
   Open http://localhost:5173. Set `VITE_API_URL=http://localhost:8000` in `app/frontend/.env`.

## Docker

From repo root:

```bash
docker compose up --build
```

- Frontend: http://localhost (port 80)
- Backend: http://localhost:8000
- MCP is internal; backend uses `GOOGLE_TRENDS_MCP_URL=http://google-trends-mcp:8080`

Set all env vars in a root `.env` (see [.env.example](.env.example)). For frontend build-time vars, pass `VITE_*` as build args in docker-compose.

## Acceptance checks

Run automated checks (health, 401 without token):

- Windows: `.\scripts\acceptance.ps1 -BaseUrl http://localhost:8000`
- Unix: `./scripts/acceptance.sh http://localhost:8000`

See [docs/todo.md](docs/todo.md) Phase 7 and [docs/constitution.md](docs/constitution.md) §13 for full manual verification.

## Docs

- [docs/constitution.md](docs/constitution.md) – architecture and rules
- [docs/todo.md](docs/todo.md) – setup and checklists
- [docs/supabase_schema.sql](docs/supabase_schema.sql) – DB schema and RLS
