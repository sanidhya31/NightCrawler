# NightCrawler · Launch status

> Development sequence and parallel-agent assignments: [development.md](../development.md).

**26 November 2026 — foundation implemented; not deployed or launch-ready.**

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
