# Security Overview — Sunrise Multispeciality Hospital

## Covered
- **Authentication & Sessions**: Argon2 password hashing, `httpOnly` + `SameSite=Lax` signed HS256 JWT cookies, server-side `sessions` revocation, and 15-minute account lockout after 5 failed logins.
- **Role & Ownership Enforcement**: `require_role("patient" | "admin")` on every protected backend route; `/me/*` routes always scope queries to `user["patient_id"]` from the session.
- **Security Headers**: `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`.
- **Privacy**: Phone numbers are masked in lists; DOBs are stored as salted SHA-256 hashes; passwords and raw DOBs are never logged.
- **Production Guard**: Backend refuses to start when `ENV=production` with the default `JWT_SECRET`.

## Future Work
- Real email/SMS verification and password-reset delivery
- Multi-factor authentication (MFA) for admin accounts
- Redis-backed distributed rate limiting
- Formal penetration testing
