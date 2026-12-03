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
- [x] Prepare and locally verify the synthetic Drive and Excel proof, including a lost upload response. [Live procedure](drive-archive-proof.md)
- [x] Operator Drive proof: approve per-file access, save one PDF, test the workbook URL in a browser with two accounts, and retry without the VPS.
- [ ] Click the private file link from inside Excel.
- [ ] Confirm installation, consent and binary delivery separately in each supported host.
- [ ] Optional GitHub destination: verify live connection, private creation, save/read, retry and distribution before offering it to users.
- [ ] Confirm the user's CV and template and resume interrupted setup.

## 2. Filters

- [ ] Save conversational preferences across restarts and apply them to real searches.
- [ ] Verify matching results, spending limits, unsupported filters and provider failures on each supported host.

## 3. Complete workflow

- [x] Build and independently review portable default PDF, workbook and ZIP delivery with version retention and safe retries. [Local evidence and limits](DELIVERY.md)
- [x] Build from a fresh local candidate clone and run the extracted skill ZIP in a fresh Python environment with no provider credentials. [First run](FIRST-USE.md)
- [x] Verify that the Codex skill listing recognizes NightCrawler from a clean checkout.
- [ ] Verify first invocation follows Apify → Google → private résumé save → filters → a 50-posting search with up to ten jobs in Main and the remaining unique postings in Backup.
- [x] Verify trial row preparation writes literal text and preserves existing rows on retry.
- [ ] Generate a truthful résumé and cover letter, then render both with real fonts and assets using a tested host or local route.
- [ ] Archive privately in Drive, link exact versions from the Excel workbook and recover from interrupted delivery without duplicates. Verify the ZIP download option.

## 4. Pilot

- [ ] Verify recovery, account isolation, spending controls and safe handling of job data.
- [ ] Check update, disconnect, removal and data deletion on supported machines.
- [ ] Observe a nontechnical user finish the full workflow without help or VPS access. Record the release decision.
- [ ] Verify the intended candidate branch or release is on GitHub and repeat the fresh check from that public ref.
