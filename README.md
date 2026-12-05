# Hospital AI Voice Agent (PS-01)

English-only AI voice agent for **Sunrise Multispeciality Hospital, Mumbai** (fictional demo data).

## Repository Structure

- `frontend/` — Next.js App Router, TypeScript, Tailwind CSS (call page + operator dashboard)
- `backend/` — FastAPI REST API, MCP server, and business services
- `agent/` — Python voice worker (LiveKit Agents, STT/LLM/TTS, safety, orchestrator)
- `evals/` — Simulated caller harness and 15-scenario regression suite
- `hospital_seed/` — Fictional hospital data and MongoDB seeding scripts
- `deploy/` — Cloud deployment scripts and Dockerfiles
- `local/` — Local development runner (`docker-compose.yml`)
- `docs/` — PRD, architecture, frontend plan, and build steps

## Setup

1. Copy `.env.example` to `.env` and fill in your credentials.
2. **Backend**:
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate   # or source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```
   Run tests:
   ```bash
   pytest
   ```
3. **Agent**:
   ```bash
   cd agent
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. **Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
5. **Run all together (Docker)**:
   ```bash
   docker compose -f local/docker-compose.yml up --build
   ```

## Embeddings & Atlas Vector Index

- The backend uses `BAAI/bge-small-en-v1.5` (`384` dimensions) via `sentence-transformers` (set `EMBEDDINGS_PROVIDER=fake` for offline/CI tests).
- If you change `EMBEDDING_DIMENSIONS`, drop and recreate the `kb_vector_index` Atlas Search index with the new dimension count, then re-run `python hospital_seed/seed_hospital.py` to replace stored embeddings.

## Providers, Mock Mode & Testing

- **Providers** (configured via `.env`):
  - `STT_PROVIDER`: `deepgram` | `whisper` | `fake`
  - `TTS_PROVIDER`: `elevenlabs` | `piper` | `fake`
  - `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_FAST`, `LLM_STRONG` (any OpenAI-compatible endpoint)
  - `AGENT_MODE=fake` runs `agent/main.py` offline without LiveKit credentials.
- **Frontend Mock Mode**: open `/?mock=booking_success` (or set `NEXT_PUBLIC_USE_MOCK=true`) to replay scenarios from `frontend/lib/mockAgent.ts` without a running backend or agent.
- **Test Commands**:
  - Backend: `cd backend && pytest`
  - Agent: `cd agent && pytest`
  - Evals: `python -m evals.runner`
  - Provider smoke: `python agent/scripts/provider_smoke.py`

## Web App & Admin Setup

1. Seed hospital data: `python hospital_seed/seed_hospital.py`
2. Create an admin account: `python backend/scripts/create_admin.py admin@sunrise.local StrongAdminPass!99`
3. Page map:
   - Public: `/`, `/login`, `/register`, `/admin/login`
   - Patient: `/dashboard`, `/dashboard/call`, `/dashboard/appointments`, `/dashboard/history`, `/dashboard/profile`
   - Admin: `/admin`, `/admin/appointments`, `/admin/patients`, `/admin/knowledge`
