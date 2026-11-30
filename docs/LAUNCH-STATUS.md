# NightCrawler launch status

**30 November 2026 · Onboarding in progress.** [Development plan](development.md) · [Delivery checklist](DEVELOPMENT-CHECKLIST.md)

| Area | Verified | Still to prove |
|---|---|---|
| Search | ChatGPT Plus web connected directly to Apify with OAuth, ran one capped LinkedIn search and returned one dataset row without the VPS.  A fresh web tab and new chat reread the same row without a new run. Desktop Codex tool also retrieved one matching row. | Full host restart, actual expiry, revocation and reconnect, ChatGPT desktop, Claude and setup by a nontechnical user. [Live record](direct-search.md) |
| Hosted connector | The Composio listing showed Install plugin on a separate personal ChatGPT Free web account. Two synthetic PDF revisions passed local validation. | Automatic review rejected the install click because it may grant persistent access to ChatGPT context. Installation approval or owner installation is needed. Actual grants and retention remain unverified. [Proof and consent details](composio-onboarding.md) |
| GitHub | The local managed connector has tests for private archive setup, exact read, retry, encrypted OAuth, restart and account isolation. Composio documents the candidate private create, file save and read tools. | Live consent, private repo creation, PDF save, exact-version readback, retry and reuse in a fresh chat through the hosted connector. [Managed fallback evidence](github-distribution.md) |
| Drive and Excel | All 52 local tests passed. The operator approved per-file Drive access. Live save created one private folder and one private synthetic PDF. Readback matched the source bytes and retry reused the same folder and file IDs. The XLSX pairs the existing CBRE Apify row with the verified Drive preview URL. The owner opened that URL in the browser, and a signed-out download redirected to Google sign-in. | Click the link from Excel, verify denial for a signed-in unrelated Google account, and repeat the complete workflow in personal ChatGPT web. Its Google Drive plugin lists folder creation, file upload and raw-file fetch. The connection and actual grant remain pending. [Drive proof](drive-archive-proof.md) |
| Documents | Legacy HTML/Chromium rendering exists. | Test host or packaged local generation of the actual LaTeX documents and verify PDFs with the VPS offline. |
| Optional backend | Python/SQLite onboarding, encrypted credentials, migration and session-bound state preserved. All 52 backend tests passed on macOS in the existing Python 3.12 connector environment. | Hosted CI and Ubuntu deployment remain unverified. Neither blocks direct search. |

**Next:** Verify the [one-PDF Drive proof](drive-archive-proof.md) from Excel and as an unrelated signed-in Google account, then check the live permission and file operations in personal ChatGPT web. Keep GitHub optional, reuse the existing Apify result and keep the VPS outside the flow.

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
