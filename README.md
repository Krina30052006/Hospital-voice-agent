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
