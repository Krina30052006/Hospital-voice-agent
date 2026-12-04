# Demo Script & Deployment Notes

## Atlas Network Allowlist Trade-off
For the live demo, Cloud Run egress IPs are dynamic by default. Allowing `0.0.0.0/0` in MongoDB Atlas Network Access unblocks Cloud Run quickly, while production deployments should use Cloud NAT with a static egress IP.

## Demo Flow (5 minutes)
1. **Dashboard Overview (`/dashboard`)**: Show Cost per Resolved Call, P95 latency, and **0 False Confirmations**.
2. **Happy Path (`/`)**: Book Dr. Sneha in Cardiology; show up to 3 slot cards, read-back confirmation sheet, and mint success card (`readback_verified: true`).
3. **Honest Failures (`/dashboard/evals`)**: Show Scenario 4 (slot taken) and Scenario 9 (API timeout) with Fault Injection chips and DB assertions.
4. **Emergency (`/`)**: Say *"I have chest pain"* → instant full-viewport rose takeover (`112`, `108`, Gate 2) and logged escalation in `/dashboard/escalations`.
5. **Handoff & Call Detail**: Request human when unavailable → callback capture; open `/dashboard/calls/[id]` to show per-turn latency and `call_id` trace.
