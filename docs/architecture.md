# Architecture — Sunrise Multispeciality Hospital Web App

## Collections (MongoDB)

- **`users`**: `email` (unique, lowercase), `password_hash` (Argon2/bcrypt), `role` (`patient` | `admin`), `patient_id` (for patients), `name`, `status` (`active` | `locked` | `disabled`), `failed_login_count`, `locked_until`, `created_at`, `last_login_at`.
- **`sessions`**: `jti` (unique), `user_id`, `role`, `created_at`, `expires_at` (TTL index), `revoked`, `ip_hash`.
- **`call_logs`**: existing call fields plus `user_id` and `patient_id` so history is scoped to the authenticated patient.
- **`patients`**: `name`, `phone` (unique), `dob_hash` (SHA-256).
- **`audit_logs`**: records tool calls, logins, failed logins, role-protected reads, admin phone reveals, and admin writes.

## Authentication & Authorization

- **Session Cookie**: `httpOnly`, `SameSite=Lax`, `Secure` in production, holding an HS256 JWT (`sub`, `role`, `jti`, `exp`).
- **FastAPI Dependencies**: `require_user`, `require_role("patient")`, `require_role("admin")` validate the cookie JWT and check `sessions.revoked == False`. `require_agent_key` (`X-Agent-Key`) is kept for agent-to-backend calls.
- **Routes**:
  - `/auth/*`: `POST /auth/register`, `POST /auth/login`, `POST /auth/admin/login`, `POST /auth/logout`, `GET /auth/me`.
  - `/me/*`: `GET/PATCH /me/profile`, `POST /me/change-password`, `GET /me/appointments`, `POST /me/appointments/{id}/cancel`, `POST /me/appointments/{id}/reschedule`, `GET /me/calls`, `GET /me/calls/{id}`, `DELETE /me`.
  - `/admin/*`: metrics, calls, escalations, evals, appointments, patients (with `reveal-phone`), doctors/slots, knowledge base, users, and audit logs.
  - `/calls/*`: `POST /calls/token` (patient-only) and `POST /calls/validate-token` (agent-only).

## Authenticated Call-Identity Flow

1. Logged-in patient opens `/dashboard/call` and requests `POST /calls/token` to receive a short-lived signed call token + room name.
2. Next.js `/api/livekit-token` mints the LiveKit room token with the call token in participant metadata.
3. The LiveKit agent validates the metadata token via `POST /calls/validate-token` (`X-Agent-Key`), marks it used, sets `session.verified_patient_id` (`verified_via="login"`), and creates the `call_logs` entry with `user_id` and `patient_id`.
4. Login-verified callers skip spoken DOB verification for their own appointments, while explicit `"yes"` confirmation is still required for book/reschedule/cancel.
