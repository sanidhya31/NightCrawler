# NightCrawler technical handover

Prepared 29 November 2026. Resume in /Users/sanidhyapurohit/Documents/Launchpad/NightCrawler.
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

Candidate implementation is FastMCP GitHubProvider/OAuthProxy with persistent encrypted storage, stable signing/encryption keys, PKCE/state protections and resource/audience binding. A worker installed FastMCP 4.2.6 in /tmp/nightcrawler-connector-py312 and inspected its provider source. This is worker-reported preparation, not an implemented or independently tested connector. Temporary environment may disappear.

Chosen hosting preparation is one Render service with persistent disk. Research estimated $7/month compute plus $0.25/GB/month disk, with possible extra charges. Verify actual checkout before requesting spending approval. Hosting is a service dependency even though the personal VPS is absent.

Public distribution requires controlled HTTPS origin/domain verification, OpenAI publisher identity and permissions, current tool scan, privacy/support/terms pages, demo and review cases. Research found a global-residency project requirement. Confirm current portal requirements. Workspace publication cannot reach unrelated personal accounts. Public approval and actual second-account availability remain unproved. Details and sources are in docs/github-distribution.md.

## Exact development state

Branch codex/onboarding-foundation. Last pre-handover commit 2976bd1.
Prior documentation commits include b631f69, 2cd42a0, e87ddb0 and da2c367. No push or deployment.

Current untracked work, deliberately preserved:
- backend/nightcrawler/archive.py
- backend/tests/test_archive.py
- docs/github-distribution.md

GitHubArchive().save(token, path, bytes) currently calls GitHub REST using httpx, chooses nightcrawler-archive, verifies authenticated ownership/private visibility, handles create races and file conflicts, compares existing bytes, commits via Contents API, and reads back at the returned SHA. Max file size is 1 MB. No MCP/OAuth wiring exists. No connector/ directory was present at handover inspection.

Worker reported 11 mocked tests passed; the lead has not rerun or independently reviewed them. No live API proof. Remaining code concerns identified by inspection:
- Existing same-name private repo is reused without proof it belongs to NightCrawler. Must handle unrelated-name collision safely before writes.
- save performs verification internally but there is no standalone exact-version retrieval tool.
- Review concurrency, malformed responses, credential redaction and account isolation before integration.
- A full connector and combined test run remain outstanding.

Workers stopped after usage-limit errors. No independent implementation review completed. Do not label this increment ready or committed. Preserve the untracked code while reviewing it.

## Tools and permissions

The prior session provided shell/git, official web research, CUA browser control, parallel agents and installed GitHub/Apify connectors. Rediscover capabilities in the new conversation; tool availability is session-specific. Codex connector capabilities do not prove ChatGPT web support.

Local Chrome access is explicitly denied. Cloud GitHub navigation is approved, but permission/consent screens require user review. Browser sessions are not OAuth API proof. Never ask for passwords or expose tokens.

User authorizes implementation, parallel work, tests and focused local commits. Ask only for missing account/domain access, unavoidable login/consent and actual spending/publication approval. Earlier request to choose an architecture before developing is superseded by the managed-connector authorization. Existing repo-scope test approval persists. New scopes require review.

## Next actions

1. Review and fix archive.py, including existing-repository collisions; run meaningful mocked tests and independently review.
2. Implement connector tools for setup, save and exact-version read using the server-held authenticated token. No tool argument may select another user's credentials.
3. Add maintained OAuth integration, encrypted persistent storage, discovery, PKCE, state/replay defenses, expiration/reconnect handling and bounded inputs. Verify real framework behavior.
4. Prepare pinned dependencies, Docker/Render configuration, domain challenge, health checks and public plugin package/skill. Test combined service locally. Keep mock evidence explicit.
5. Commit completed reviewed work and update plan/checklist/status.
6. Finish all independent preparation before requesting operator access to hosting/domain, GitHub registration and OpenAI publisher portal. Present exact settings and spending amount. Handle secrets in protected operator interfaces.
7. Deploy only after spending/access approval, verify live OAuth, prepare review materials, then request publication approval.
8. Run the full acceptance test on a second personal ChatGPT web account after installation is available. Record actual account/interface, grant, repository ID/privacy, commit SHA, exact bytes and retry identity. If publication or account capability blocks it, report that precise external gate.

Stop further experiments until the user resumes development in the new conversation.
