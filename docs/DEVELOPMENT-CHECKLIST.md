# NightCrawler delivery checklist

Use the [development plan](development.md) for each task’s owner, goal, result and acceptance check. Run product checks with the VPS unavailable.

## 1. Onboarding

- [x] ChatGPT Plus web → Apify browser approval → one capped LinkedIn search → one job returned. [Live evidence](direct-search.md)
- [x] Reopened ChatGPT web in a fresh tab and chat and read the existing dataset.
- [ ] Verify full host restart, actual token expiry, revocation and reconnect using the same dataset.
- [ ] Test ChatGPT desktop and Claude separately using the shared instructions.
- [ ] Watch a nontechnical user complete setup without help, API keys, config edits or developer tools.
- [x] Read the existing README through ChatGPT web’s installed GitHub plugin. [Connection evidence](provider-registration.md)
- [x] Implement and independently review the managed GitHub archive locally. Tested OAuth and archive behavior using simulated GitHub. [Evidence](github-distribution.md)
- [ ] Deploy the connector and test real GitHub consent, private creation, save/read, restart and retry.
- [ ] Complete OpenAI review, publish with approval, and verify installation, archival and user isolation on separate personal ChatGPT web accounts.
- [ ] Test Google Sheet creation, write, read and safe retry without the VPS.
- [ ] Confirm the user's CV and template and resume interrupted setup.

## 2. Filters

- [ ] Save conversational preferences across restarts and apply them to real searches.
- [ ] Verify matching results, spending limits, unsupported filters and provider failures on each supported host.

## 3. Complete workflow

- [ ] Generate a truthful résumé and cover letter, then render both with real fonts and assets using a tested host or local route.
- [ ] Archive privately, link from the sheet, retrieve the exact versions next day and recover from interrupted delivery without duplicates.

## 4. Pilot

- [ ] Verify recovery, account isolation, spending controls and safe handling of job data.
- [ ] Check update, disconnect, removal and data deletion on supported machines.
- [ ] Observe a nontechnical user finish the full workflow without help or VPS access. Record the release decision.
