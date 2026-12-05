# Product Requirements Document — Sunrise Multispeciality Hospital (PS-01)

English-only AI voice agent and patient/admin web application for **Sunrise Multispeciality Hospital, Mumbai** (fictional demo data).

## Personas

1. **Public Visitor**: Views hospital overview, departments, OPD timings, and emergency numbers (`112` / `108`) on `/`.
2. **Patient User**: Registers or logs in via email/password, manages their own appointments and call history, and talks to the AI voice assistant as an authenticated caller.
3. **Admin (Hospital Staff)**: Logs in via `/admin/login` (seeded/CLI accounts only) to monitor calls, emergencies, appointments, patients, doctors/slots, knowledge base chunks, users, evals, and audit logs.

## Functional Requirements

### Accounts, Login & Roles (`FR-A`)
- **FR-A1 (P0)**: Patient self-registration (`/register`) with name, email, phone, DOB, and password; links to existing `patients` record by phone + DOB hash or creates a new one.
- **FR-A2 (P0)**: Separate patient (`/login`) and admin (`/admin/login`) login flows using `httpOnly` signed JWT cookies (`session`) backed by server-side `sessions` records.
- **FR-A3 (P0)**: Role-based access control (`patient`, `admin`) enforced on every backend route; public admin sign-up is out of scope.
- **FR-A4 (P1)**: Password reset flow (demo mode logs reset link to backend logs; real email sending is out of scope).

### Patient Dashboard & History (`FR-P`)
- **FR-P1 (P0)**: Patient overview (`/dashboard`) with next appointment, quick action to call the AI assistant, recent activity, OPD timings, and `112`/`108` emergency strip.
- **FR-P2 (P0)**: Authenticated voice call (`/dashboard/call`) where the agent knows the caller's identity via a short-lived signed call token.
- **FR-P3 (P0)**: Self-service appointments (`/dashboard/appointments`) for upcoming, past, and cancelled appointments with atomic cancel/reschedule and verified read-back.
- **FR-P4 (P1)**: Call history (`/dashboard/history`) showing the patient's own past calls, summaries, and transcripts.
- **FR-P5 (P1)**: Profile (`/dashboard/profile`) for name updates, password changes, and account deletion requests.

### Admin Console (`FR-AD`)
- **FR-AD1 (P0)**: Overview metrics (`/admin`), call logs & audit trails (`/admin/calls`), escalations (`/admin/escalations`), and evals (`/admin/evals`).
- **FR-AD2 (P0)**: Appointment management (`/admin/appointments`) with cancel-on-behalf (reason required, audit-logged).
- **FR-AD3 (P1)**: Patient directory (`/admin/patients`) with masked phones by default and audit-logged reveal.
- **FR-AD4 (P1)**: Doctor/slot management (`/admin/doctors`) and FAQ knowledge base management (`/admin/knowledge`) with automatic re-embedding.
- **FR-AD5 (P1)**: User management (`/admin/users`) and filterable audit logs (`/admin/audit`).

## Scope
- **In scope**: English-only voice & web app, fictional hospital data, `httpOnly` cookie sessions, patient self-service, admin console.
- **Out of scope**: Public admin sign-up, real email/SMS delivery, multi-language/Hinglish detection, medical advice or diagnosis.
