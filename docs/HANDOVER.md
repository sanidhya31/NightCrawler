# NightCrawler technical handover

Updated 29 November 2026. Resume in /Users/sanidhyapurohit/Documents/Launchpad/NightCrawler.
Read applicable AGENTS.md, this file, docs/development.md, docs/provider-registration.md, docs/github-distribution.md and docs/LAUNCH-STATUS.md. Inspect git status before editing.

## Objective and acceptance

Build a conversational job-search and application skill reusable across ChatGPT and Claude. Order is onboarding → filters → complete workflow → pilot.

Current focus is GitHub archiving. Separate personal ChatGPT web accounts must install the connection, sign in and approve GitHub access. Users must never create developer apps, copy keys, edit configuration, create repositories manually or install dependencies. The personal VPS must not be required. Credentials must remain outside model context.

Required live test on a second personal ChatGPT account:
1. Install and authorize.
2. Automatically create a private repository owned by that user.
3. Commit a harmless file.
4. Retrieve its exact version by commit SHA.
5. Repeat setup/save and prove no duplicate repository or unnecessary commit.

Documentation, mocked tests, website automation and Codex/Claude-only tests cannot pass this acceptance test.

## Existing architecture and files

- .claude/skills/apply-prep/SKILL.md and apply-prep-setup/SKILL.md describe the legacy local workflow.
- scripts/upload_github.py expects config.json github owner/repo/branch/local_clone, an existing local clone and machine Git authentication. It copies PDFs, commits/pushes, then updates Sheets using a Google service account. It creates no repository. Links follow a branch.
- backend/nightcrawler/app.py, store.py and providers.py provide Python 3.12/FastAPI/SQLite onboarding, encrypted credentials, invitations and session-bound authorization state. They are preserved optional assets.
- backend/README.md explains that foundation. Its older live-Apify disclaimer is stale relative to docs/direct-search.md.
- docs/development.md owns task goals, dependencies and acceptance. O6 is GitHub onboarding.
- docs/direct-search.md holds live Apify evidence. docs/apify-proof.md holds earlier investigation.
- docs/DEVELOPMENT-CHECKLIST.md and LAUNCH-STATUS.md track release readiness.
- Developer runtime lives under /Users/sanidhyapurohit/Documents/Launchpad/.tooling.

## Verified results and failed experiments

| Area | Evidence |
|---|---|
| Apify | ChatGPT Plus web → browser OAuth → one capped LinkedIn Actor run → one dataset row passed. Recorded cap $0.05; exact billing unavailable. Fresh tab/new chat read the existing dataset. |
| Apify pending | Full browser-process restart, actual expiry/refresh, revoke/reconnect, desktop ChatGPT and Claude. Do not run another scraper or change this route. |
| Installed GitHub plugin | ChatGPT web read the existing NightCrawler README. No create-repository action was exposed in the tested plugin. A general Write badge does not establish this operation. |
| Official GitHub hosted MCP | https://api.githubcopilot.com/mcp/ documents repository/file tools and OAuth. ChatGPT displayed a preconfigured client, but setup with only repo scope failed with “Couldn't register an OAuth client” before consent. Exact internal cause unknown. GitHub lacks dynamic client registration for this route. |
| Website automation | Work requested local Chrome access; it was declined. Approval review then blocked cloud GitHub navigation as bypassing that denial. After explicit cloud-only approval, Work reported hosted browser unavailable in that session. This route is closed for OAuth proof. |
| Google Sheets | Research supports drive.file for app-created/selected files, Drive MCP create_file plus Sheets write/read. Operator OAuth setup and all live writes remain pending. No broader Drive grant authorized. |
| Documents | Legacy HTML/Chromium rendering exists. LaTeX generation and PDF delivery remain unproven. |

Work test conversation: https://chatgpt.com/c/6b0b7ad5-c470-83ed-ac2e-b98bfecfa0f4
No GitHub repository or file has been created by the live tests.

## Chosen implementation and distribution

User now authorizes building a managed-hosted connector. Implement a remote MCP service on a NightCrawler-controlled HTTPS origin. Use a maintained OAuth framework, keep GitHub tokens encrypted on the service, and give ChatGPT connector-scoped tokens. Publish through OpenAI's public plugin directory so unrelated personal accounts can install.

The implemented service uses the pinned FastMCP OAuth proxy, GitHub's OAuth App flow, encrypted persistent OAuth state and a SQLite registry of immutable archive IDs. The MCP server exposes setup, save and exact-version read. Use the [deployment and review runbook](github-distribution.md) for evidence, operator settings, submission material and the remaining acceptance record.

## Development state

Branch `codex/onboarding-foundation`. The original archive implementation and tests were preserved and extended. The managed connector, deployment configuration and plugin package source are ready for operator setup. Local tests use simulated GitHub. The previous public GitHub read and the separate Apify proof remain the live evidence.

The connector has had an independent core review. The reported races were handled with repository identity/privacy checks and a per-state callback lock. The public directory's third-party connector eligibility, real Render checkout, deployed GitHub write, portal scan, review and second-account installation require external verification.

## Tools and permissions

The prior session provided shell/git, official web research, CUA browser control, parallel agents and installed GitHub/Apify connectors. Rediscover capabilities in the new conversation; tool availability is session-specific. Codex connector capabilities do not prove ChatGPT web support.

Local Chrome access is explicitly denied. Cloud GitHub navigation is approved, but permission/consent screens require user review. Browser sessions are not OAuth API proof. Never ask for passwords or expose tokens.

User authorizes implementation, parallel work, tests and focused local commits. Ask only for missing account/domain access, unavoidable login/consent and actual spending/publication approval. Earlier request to choose an architecture before developing is superseded by the managed-connector authorization. Existing repo-scope test approval persists. New scopes require review.

## Next actions

1. Confirm the Render workspace, stable hostname, publisher identity and support contact. Check the actual Render quote and obtain spending approval before provisioning.
2. Register the operator-owned GitHub OAuth App, configure the managed service and verify HTTPS and live GitHub OAuth and private archive writes.
3. Use the verified OpenAI publisher to confirm the domain, scan the three tools, and complete live reviewer cases and walkthrough. Seek approval before submitting for review or publishing.
4. Run the second personal ChatGPT web acceptance after publication. Record the exact bytes and SHA, duplicate-safe retry, isolation, and managed restart separately.
