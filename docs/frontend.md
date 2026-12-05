# Frontend Specification — Sunrise Multispeciality Hospital

## Design System
- **Bento Grid + Claymorphism**: pastel palette (`--clay-sky`, `--clay-mint`, `--clay-lilac`, `--clay-butter`, `--clay-peach`, `--clay-rose`), `Fredoka` display headings, `Nunito` body text, soft clay borders/shadows, and `prefers-reduced-motion` support.

## Route Groups & Page Map

- **`(public)`**:
  - `/` — Public landing page (hospital name, emergency `112`/`108` strip, departments, OPD timings, login/register CTAs).
  - `/login` — Patient login.
  - `/register` — Patient registration.
  - `/admin/login` — Separate admin login.
- **`(patient)`** (`/dashboard/*`):
  - `/dashboard` — Patient overview.
  - `/dashboard/call` — AI voice assistant call page.
  - `/dashboard/appointments` — Upcoming, past, and cancelled appointments.
  - `/dashboard/history` — Previous calls and transcripts.
  - `/dashboard/profile` — Profile, password change, account deletion.
- **`(admin)`** (`/admin/*`):
  - `/admin` — Overview metrics.
  - `/admin/calls`, `/admin/calls/[id]` — Call logs, transcripts, audit trail.
  - `/admin/escalations` — Emergencies and handoffs.
  - `/admin/appointments` — All appointments + cancel on behalf.
  - `/admin/patients` — Patient directory + logged phone reveal.
  - `/admin/doctors` — Doctors, departments, slot management.
  - `/admin/knowledge` — FAQ chunk management.
  - `/admin/evals` — Latest evaluation results.
  - `/admin/users` — User lock/unlock/disable + create admin.
  - `/admin/audit` — Filterable audit logs.

## Middleware & States
- `middleware.ts` verifies the `session` cookie JWT with `jose` (`JWT_SECRET`, server-side only) and enforces role redirects:
  - Logged out on `/dashboard/*` → `/login?next=<path>`
  - Logged out on `/admin/*` → `/admin/login`
  - Patient on `/admin/*` → `/dashboard`
  - Admin on `/dashboard/*` → `/admin`
- Includes dedicated states for logged-out, session expired, forbidden (`403`), and not-found (`404`).
