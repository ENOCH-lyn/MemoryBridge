# Security Policy

## Supported versions

Security fixes are provided for the latest released `0.4.x` line. Older snapshots
are not supported.

## Reporting a vulnerability

**Do not open a public issue for security problems.** Use GitHub's private
vulnerability reporting:

<https://github.com/enoch-lyn/memorybridge/security/advisories/new>

Include affected version, reproduction steps, impact, and any relevant logs or
configuration (remove secrets, database contents, and personal memories first).

We will acknowledge the report, investigate, and coordinate a fix and disclosure.

## Security model and deployment checklist

MemoryBridge is a single-user, self-hosted service. It is not an end-to-end
encrypted store; data is stored in plaintext SQLite and readable by the server
operator.

- Change the default `admin` password immediately after first start.
- Terminate TLS at a reverse proxy (Caddy, Cloudflare Tunnel, Tailscale, etc.).
  Do not expose the Hub port (`8787` by default) directly to the internet.
- Behind a trusted proxy, set `MEMBRIDGE_COOKIE_SECURE=1` and
  `MEMBRIDGE_TRUST_PROXY=1`.
- Prefer per-device API tokens over the legacy static `MEMBRIDGE_TOKEN`; revoke
  tokens that are no longer needed.
- Keep `.env`, `*.db`, backups, and API tokens out of Git and out of public
  issue reports.
- Backups are full database copies. Protect them with the same care as the
  original data.
- Use `scope=all` deliberately; it is an administrative cross-project read.

## Built-in protections

- PBKDF2-HMAC-SHA256 password hashes with per-password salts.
- HttpOnly, SameSite=Lax sessions; Secure cookies behind HTTPS.
- Per-IP login throttling.
- CSP, nosniff, frame deny, referrer-policy and permissions-policy headers.
- Sandboxed path handling for skill files and static assets.

For deployment hardening, see the [README](README.md) and the
[acceptance and audit record](doc/验收/MemoryBridge-验收与审计记录-2026-12-16.md).
