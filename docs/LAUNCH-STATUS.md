# NightCrawler launch status

**30 November 2026 · Onboarding in progress.** [Development plan](development.md) · [Delivery checklist](DEVELOPMENT-CHECKLIST.md)

| Area | Verified | Still to prove |
|---|---|---|
| Search | ChatGPT Plus web connected directly to Apify with OAuth, ran one capped LinkedIn search and returned one dataset row without the VPS.  A fresh web tab and new chat reread the same row without a new run. Desktop Codex tool also retrieved one matching row. | Full host restart, actual expiry, revocation and reconnect, ChatGPT desktop, Claude and setup by a nontechnical user. [Live record](direct-search.md) |
| Hosted connector | The Composio listing showed Install plugin on a separate personal ChatGPT Free web account. Two synthetic PDF revisions passed local validation. | Automatic review rejected the install click because it may grant persistent access to ChatGPT context. Installation approval or owner installation is needed. Actual grants and retention remain unverified. [Proof and consent details](composio-onboarding.md) |
| GitHub | The local managed connector has tests for private archive setup, exact read, retry, encrypted OAuth, restart and account isolation. Composio documents the candidate private create, file save and read tools. | Live consent, private repo creation, PDF save, exact-version readback, retry and reuse in a fresh chat through the hosted connector. [Managed fallback evidence](github-distribution.md) |
| Drive and Excel | All 52 local tests passed. The operator approved per-file Drive access. Live save created one private folder and one private synthetic PDF. Readback matched the source bytes, and retry reused the same folder and file IDs. The owner opened the workbook's Drive URL in the browser, and an unrelated signed-in account was denied. The built-in ChatGPT web plugin requested full Drive access. The Google-hosted custom MCP settings are prepared for `drive.file`. | Click the link from Excel. Register the operator web OAuth client, confirm the grant and repeat the complete workflow in personal ChatGPT web. [Drive proof](drive-archive-proof.md) |
| Documents and delivery | Portable NightCrawler skill packages confirmed drafts into two-job PDF, Excel and ZIP output. Ten delivery tests pass, independent review completed, default PDF pages and workbook visually checked. Identical and concurrent retries preserve one batch. | Personal ChatGPT web skill installation and file execution, end-to-end Drive transfer, Excel link click and actual user-supplied templates. [Delivery increment](DELIVERY.md) |
| Optional backend | Python/SQLite onboarding, encrypted credentials, migration and session-bound state preserved. All 52 backend tests passed on macOS in the existing Python 3.12 connector environment. | Hosted CI and Ubuntu deployment remain unverified. Neither blocks direct search. |

**Fresh checkout:** An anonymous GitHub clone returned `main` at `4fe4651`, which predates the portable pilot. The local delivery candidate at `250f593` passed a clean dependency install and ran from an extracted skill ZIP without provider credentials. Verify the GitHub ref before testing remote installation.

**First Codex desktop pilot (`c156cf8`).** The user's test report records a live Apify search after a callback retry, file creation and Sheets write/read through one Google connection, one shortlisted job in a private Google Sheet, and four draft PDF targets in the tracker and Excel. Launch required a prompt. Tailoring and tracker link updates required follow-up. The archive used a single job folder in My Drive.

**Next:** Verify the updated skill with a second fresh user. Check the first-launch command, account grants, new-chat résumé and connection reuse, the date/job Drive hierarchy, exact file access from Excel, and a revision retry that preserves previous PDFs without duplicates. Personal ChatGPT web and Claude Code still need their own end-to-end trials. [First-use guide](FIRST-USE.md).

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
