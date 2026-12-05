# Known Issues & Pending Verification

1. **Test Suites Not Executed in Sandbox**: `python.exe` / `.venv` were inaccessible in the sandboxed environment, so `backend` `pytest`, `agent` `pytest`, `python -m evals.runner`, and `provider_smoke.py` need to be run locally to confirm all tests pass after Steps 1–7.
2. **LiveKit Audio Track Publishing**: `agent/main.py` wires `run_livekit_session` with room connection, data-channel `AgentEvent`s, UI actions, and silence timeout; full bidirectional audio track subscription/publishing should be verified with live `LIVEKIT_URL` / `LIVEKIT_API_KEY` / `LIVEKIT_API_SECRET` credentials.
3. **Frontend `vitest` Dependency**: `frontend/tests/events.test.ts` imports `vitest`, which is not currently listed in `frontend/package.json` `devDependencies` or `scripts`.
