# NightCrawler · Launch status

> Development sequence and parallel-agent assignments: [development.md](development.md).

**26 November 2026 — foundation implemented; not deployed or launch-ready.**

## Stage 1A · 27 November 2026

| Task | Result and evidence |
|---|---|
| O1 | Host-independent API start/resume works locally. SQLite upgrade preserves existing users, sessions and credentials. One-time callback state is bound to the initiating session and provider. [Shared contract](onboarding-contract.md) |
| O2 | Live public Apify discovery passed. Client registration, browser callback, consent, saved grant, refresh/reconnect and an Actor run still need proof. [Procedure and inputs](apify-proof.md) |
| O3 | Official GitHub and Google registration, permissions and resource checks documented. Live account tests remain for Stage 1B. [Operator guide](provider-registration.md) |
| O4 | Combined suite passed locally on macOS, 25 tests with temporary SQLite databases. Provider responses in the suite are mocked. HTTP start/resume, session expiry, isolation, redaction, state expiry and replay covered. Ubuntu CI configured, first hosted run pending. |

**Handoff.** Stage 1B can reuse the contracts, authorization-state storage, test suite and registration guides. Stage 1A remains open. Implement the browser handoff and Apify callback against an accepted client registration, then use a registered HTTPS callback, authorized test account and selected Actor with an agreed test budget to finish the live proof. User acceptance and deployment remain pending.

## Completed locally

- [x] Inspect current setup and integration dependencies.
- [x] Add a separate Python 3.12 backend with locked dependencies.
- [x] Persist per-user onboarding state and one-use invitations.
- [x] Encrypt provider credentials; hash user sessions; isolate user access.
- [x] Implement admin-managed Apify credential verification and disconnection.
- [x] Add automated security/state/provider-boundary tests.
- [x] Prepare localhost-only Ubuntu container configuration (not built yet).

## Next development gates

1. [ ] User authentication/recovery and browser OAuth session/state handling.
2. [ ] Register provider applications; verify Apify OAuth integration setup.
3. [ ] GitHub authorization → private repo creation → upload/read test.
4. [ ] Google OAuth/app verification → tracker creation/update test.
5. [ ] MCP/host adapter and guided onboarding; validate one host, then another.
6. [ ] Clean-machine installer, CV/template onboarding, and first-run checks.
7. [ ] Filters, document workflow, scheduling, and nontechnical user acceptance.

## Deployment inputs

- VPS OS: **Ubuntu** (confirmed); version and architecture still needed.
- Backend domain/subdomain and existing reverse-proxy setup: pending.
- First LLM host to validate: pending; shared backend must stay host-independent.
- Provider app registrations and allowed callback URLs: pending.
- SSH deployment access: later via an existing key or secure host connection;
  no passwords or API keys in chat.

## Audit findings to resolve before migrating the old pipeline

- Legacy setup asks users for Google service-account JSON and Apify tokens.
- Pipeline shares `config.json`, `.env`, and output directories across runs.
- GitHub uploader requires an existing local clone and Git authentication.
- Search rotates Apify tokens on broad errors; hosted users must have isolated
  credentials and explicit quota failures instead.
- Existing renderer is HTML/Chromium, not the planned LaTeX backend.
- Scheduling scripts are Windows/Claude-specific.
- Tracker uses USER_ENTERED for job data; the hosted migration must prevent
  spreadsheet formula injection from scraped titles, company names, and notes.

The legacy pipeline has not been wired into the new service or changed by this
increment. A health check passing means the server runs, not that onboarding or
the complete product is ready.
