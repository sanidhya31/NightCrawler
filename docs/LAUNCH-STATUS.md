# NightCrawler launch status

**28 November 2026 · Onboarding in progress.** [Development plan](development.md) · [Delivery checklist](DEVELOPMENT-CHECKLIST.md)

| Area | Verified | Still to prove |
|---|---|---|
| Search | ChatGPT Plus web connected directly to Apify with OAuth, ran one capped LinkedIn search and returned one dataset row without the VPS.  A fresh web tab and new chat reread the same row without a new run. Desktop Codex tool also retrieved one matching row. | Full host restart, actual expiry, revocation and reconnect, ChatGPT desktop, Claude and setup by a nontechnical user. [Live record](direct-search.md) |
| GitHub | ChatGPT web read the existing README. GitHub’s hosted server offers private repo creation and file tools. ChatGPT failed to register the advertised OAuth client before consent. | OAuth setup is prepared. A working registered client and personal-account distribution remain blocked. Website automation is excluded from OAuth proof. Private creation, readback and retry remain pending. [Evidence](provider-registration.md) |
| Sheets | Google documents per-file access for tracker creation through Drive and cell writes and reads through Sheets. ChatGPT’s Sheets setup requires client configuration. | Operator OAuth setup, consent, live tracker test and nontechnical onboarding. [Evidence](provider-registration.md) |
| Documents | Legacy HTML/Chromium rendering exists. | Test host or packaged local generation of the actual LaTeX documents and verify PDFs with the VPS offline. |
| Optional backend | Python/SQLite onboarding, encrypted credentials, migration and session-bound state preserved. Last integrated local suite passed 25 tests on macOS. | Hosted CI and Ubuntu deployment remain unverified. Neither blocks direct search. |

**Next:** Resolve GitHub registered-client setup and personal-account distribution, and await Google client setup. Leave the Apify host restart pending until explicitly resumed. Record the expiry evidence before replacing the grant. Continue onboarding before filters, the complete workflow and pilot. The VPS Apify client, credential management and search proxy are retired from the product search plan.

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
