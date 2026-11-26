# NightCrawler · Simple Setup Checklist

> Development sequence and parallel-agent assignments: [development.md](../development.md).

> **Goal:** Install → connect accounts → upload CV → describe the search → receive jobs and documents.
> **User requirement:** No terminal commands, API-key copying, repository setup, or configuration-file editing.

**Status:** Planning baseline · 26 November 2026. Decisions below are proposed; unchecked items still require implementation or validation.

## 1 · Automate onboarding — first development priority

- [ ] **Build a shared backend connection.** Expose tools through MCP or supported APIs with host-specific setup adapters. **Why:** Keep NightCrawler usable across compatible LLM hosts, not tied to Claude.
- [ ] **Verify host setup.** Start with one working host connection, then test additional hosts and publish the supported list. **Why:** Installation and authorization differ by host; filtering features are not needed to validate setup.

| Done | What | How | Why |
|:---:|---|---|---|
| ☐ | Installer | Detect OS and supported host; bundle required local dependencies; register tools/skill. | Works on computers without Python. |
| ☐ | Guided connections | One resumable setup flow for Apify, GitHub, and Google. Store authorization securely. | No developer-console work for users. |
| ☐ | Apify search | Connect each user's authorized account; track its allowance; handle expiry and reconnection. | Preserve individual usage allowances without exposing keys. |
| ☐ | Private GitHub storage | After approval, create the user's private repository and upload documents automatically. | User owns their archive; VPS avoids permanent PDF storage. |
| ☐ | Google Sheets tracker | Verify OAuth permissions/app-verification requirements; create and update the sheet automatically. | Familiar results interface without manual API setup. |
| ☐ | CV and template | Import CV, confirm facts, show a default template preview; allow changes later. | Ask only for information the user can meaningfully provide. |

**Boundary:** Users complete provider signup, verification, and access approvals. Reuse GitHub sign-in for Apify where supported, but separate permissions remain. Do not build around collecting passwords or silently creating accounts. Any administrator-created Apify account arrangement requires provider approval; no automatic free-account rotation when credits run out.

## 2 · Add conversational filters and preferences

- [ ] **Understand search requests.** Translate “posted today” or “accounting jobs in Berlin” into role, location, language, freshness, and experience filters. **Why:** Users control searches through their LLM without editing configuration.
- [ ] **Save and update preferences.** Persist validated settings and let users inspect or change them conversationally. **Why:** Future searches should consistently use their choices.
- [ ] **Apply filters and ranking.** Test that saved preferences change actual search results and relevance ordering. **Why:** Conversational controls must work beyond the chat response.

## 3 · Deliver the complete workflow

- [ ] **Run the configured search:** Use the filters from phase 2; deduplicate results; distinguish zero matches from failed searches.
- [ ] **Generate documents:** Fill validated LaTeX templates on the backend; preserve confirmed facts; create separate résumé and cover-letter versions per job/language.
- [ ] **Compile and inspect:** Package fonts and LaTeX dependencies; isolate compilation; detect errors and page overflow. **Overleaf is optional, not required.**
- [ ] **Save and retrieve:** Record job ID, document path, version/commit, and status. Retrieve the same PDF for viewing and application attachment.
- [ ] **Update the tracker:** Write job details, match information, document links, and clear statuses: Prepared / Applied / Needs attention.
- [ ] **Clean temporary files:** Remove backend working files only after verified upload. Retain minimal tracking data and monitor repository growth.

## 4 · Make it reliable after setup

- [ ] **Decide scheduling:** User-triggered runs first, or explicitly supported unattended execution. Confirm where the LLM runs, whose allowance it uses, and whether the laptop must stay awake.
- [ ] **Separate preparation from submission:** Preparing documents never implies applying. Define explicit user authorization for submissions.
- [ ] **Recover gracefully:** Retry temporary failures, resume checkpoints, prevent duplicate writes, and provide plain-language repair actions.
- [ ] **Protect each user:** Isolate accounts/data; encrypt stored credentials; refresh/revoke connections; keep secrets out of GitHub, logs, and LLM prompts.
- [ ] **Control costs:** Set search/generation limits; show exhausted allowances; disclose host, API, and hosting costs. Do not promise the entire system is free.
- [ ] **Maintain the installation:** Support updates, repair, disconnect, uninstall, and explicit data-deletion choices.

## 5 · Development milestones

1. [ ] **Onboarding works:** On a clean computer, install/register the skill, connect accounts, create the private repository and sheet, and import the CV/template. Validate connections with small test operations; no advanced filters yet.
2. [ ] **Filters work:** Interpret, save, change, and apply conversational search preferences.
3. [ ] **The full workflow works:** One relevant job → tailored résumé and cover letter → private repository → working sheet links. Validate the actual LaTeX template and exact-version retrieval.
4. [ ] **Reliability works:** Complete phase 4, verify additional LLM hosts, and test failures and recovery.
5. [ ] **A nontechnical user succeeds:** Give only the install link; fix every step that requires developer assistance.
6. [ ] **Expand after validation:** More templates, additional hosts, and optional Overleaf export.

## Release gate

> A new user installs, connects accounts, imports a CV, finds a relevant job, opens its tailored PDF from the sheet, and retrieves that exact document the next day—without your help.

**Before calling it ready:** Test interrupted setup, expired authorization, exhausted allowance, failed upload, and cross-user data isolation. Research establishes feasibility; these tests establish that our implementation works.
