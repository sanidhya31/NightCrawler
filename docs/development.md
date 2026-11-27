# NightCrawler · Development Plan

> **Order:** Automated onboarding → conversational filters → complete workflow → pilot release.
> **Method:** One coordinating agent + up to three parallel workers. Small tasks, isolated branches, independent review, tested integration.

**Current priority:** Validate direct LLM-host → Apify hosted MCP search while NightCrawler is unavailable. Pause the VPS Apify OAuth client, search proxy, and subsequent phases pending this decision. [Decision and acceptance test](direct-search.md).

## Starting point

- [x] Repository cloned; foundation committed as `8898d96` on `codex/onboarding-foundation`.
- [x] Python 3.12 backend, invitations, isolated setup state, encrypted credential storage, admin-managed Apify verification; 21 local tests pass.
- [ ] Real OAuth, MCP/host adapters, installer, Google/GitHub provisioning, and Ubuntu deployment.

The current Apify admin-token route is a staging bridge. Mocked tests do not establish live provider readiness. Preserve the existing single-user pipeline until its replacement passes end-to-end checks.

## Product boundaries

- Users operate NightCrawler through their chosen **supported LLM host**. Shared backend logic must not depend on Claude.
- Installer handles dependencies; users never choose Python versions, copy keys, create repositories manually, or edit configuration.
- Users still complete provider signup, verification, and permission approvals. Password collection and silent account creation are not part of the plan.
- Generate LaTeX/PDFs on our backend; store final documents in user-owned private GitHub repositories; show results in Google Sheets.
- First release is **user-triggered**. Unattended LLM execution, automatic applications, and Overleaf integration are separate later work.

## Stage 1 · Automated onboarding — build first

### 1A · Agree interfaces and prove one connection

| Task | Owner | Goal — why this matters | Deliverable / acceptance |
|---|---|---|---|
| O1 | Lead | Keep every worker building one consistent setup that remembers each user and protects their data. | Define user/session model, DB migrations, provider lifecycle, resource IDs, errors, and API/MCP contracts. Specify account-sharing rules rather than blindly extending current uniqueness constraints. |
| O2 | Worker A | Prove users can connect Apify by signing in and approving access, without finding API keys or editing `.env`. Check whether the provider supports this before promising it. | Prove Apify client registration and authorization with an authorized test account. Record permissions, refresh/reconnect behavior, and a small Actor run. No guessed endpoints. |
| O3 | Worker B | Find the supported permissions needed to create a private GitHub repo and Google Sheet after user approval, without manual setup by the user. | Check GitHub App and Google registration requirements, scopes, callbacks, and verification requirements; document operator steps. |
| O4 | Worker C | Catch broken setup, leaked secrets, and access to another user’s data before adding more features. | Establish CI baseline and tests for isolation, expired sessions, invalid callbacks, and secret redaction. |

**Parallel:** O2–O4 can research/test independently while O1 defines contracts. Integration implementation waits for O1 and the relevant provider proof.

**Paused backend alternative — prerequisite for its live OAuth:** Prepare minimal secure HTTPS staging and registered callback URLs before O2’s live test. Until those inputs are available, continue contracts and local tests; do not mark the live gate passed. O4 can draft future callback cases, but merge tests alongside their implementation so the shared CI baseline stays green.

**Gate:** One host-neutral client can start/resume setup; one real provider authorization completes through to persisted status. Resolve any unsupported authentication assumption before expanding it.

**Expected result to hand over from 1A:** Agreed interfaces and account rules; Apify proof with live evidence; GitHub/Google connection requirements; a passing local test baseline; and a list of missing inputs or unsupported steps. Record what really worked, what failed, and the next decision. This phase proves the approach—it does not finish onboarding.

### 1B · Connect all three services in parallel

| Owner | Task | Goal — why this matters | Must demonstrate |
|---|---|---|---|
| Worker A | O5 · Apify onboarding | Let users connect job search without handling keys; keep each account’s access and usage separate. | Authorize → verify usable search access → reconnect/disconnect; one user's allowance and credentials stay isolated. |
| Worker B | O6 · GitHub onboarding | Give users a private home for their documents without asking them to create or configure a repository. | Authorize → create private repo → upload/read a test file; retry does not duplicate repositories. |
| Worker C | O7 · Google onboarding | Give users a ready-to-use results sheet without asking them to configure Google APIs. | Authorize → create sheet → write/read a test row; retry does not duplicate sheets. |
| Lead | Integrate | Make the three account connections behave like one setup users can safely resume. | Wire routes, state transitions, migrations, credential lifecycle, and recovery into one resumable journey. |

**Gate:** Real connections work, permission denial is recoverable, and the user never handles an API key. Provider credentials stay on the backend and out of LLM context.

**Expected result to hand over from 1B:** Working, tested connections to all three services, saved separately for each user, with reconnect/disconnect and recovery behavior documented.

### 1C · Make setup usable

| Owner | Task | Goal — why this matters | Must demonstrate |
|---|---|---|---|
| Worker A | O8 · MCP and host adapters | Let supported LLM hosts use the same service, so users are not tied to Claude. | Setup tools work in the first host, then a second distinct host using the same backend; publish only tested compatibility. |
| Worker B | O9 · Installer | Let someone with no programming tools install and maintain NightCrawler without terminal commands. | Install/register, update, repair, uninstall on clean macOS and Windows machines without Python/Git/LaTeX; handle signing/notarization requirements. |
| Worker C | O10 · Guided onboarding | Guide users through necessary choices once and let them continue if setup is interrupted. | Resume after interruption; import CV; confirm extracted facts; choose/default a template; display connection status clearly. |
| Lead | Integrate | Make installation, account setup, and LLM tools work as one complete onboarding experience. | Connect actual tools, setup screens, installer, and backend; move completed setup beyond the current permanent `ready: false`. |

**Dependency:** O8–O10 may build against frozen contracts earlier, but stage completion requires O5–O7 live tests.

**Your first test:** Install → connect accounts → confirm profile/template → see private repo and sheet ready. No developer assistance. This is setup readiness, not proof of the complete document pipeline.

**Expected result to hand over from 1C:** A tested installer and guided setup, a user profile/template, a private repository, a results sheet, and tested LLM-host connections. A nontechnical user has completed setup without developer help.

## Stage 2 · Conversational filters

- [ ] **Worker A — F1:** Validate and persist roles, location, language, experience, freshness, remote preference, and volume. **Goal:** Remember what jobs the user wants without repeated setup.
- [ ] **Worker B — F2:** Apply those settings to provider queries and ranking; distinguish unavailable filters and source failures from zero matches. **Goal:** Make the user’s preferences actually change the jobs returned.
- [ ] **Worker C — F3:** Test conversational tool calls and changes across the two validated hosts. **Goal:** Make natural-language changes work consistently in both supported hosts.
- [ ] **Lead:** Freeze F1's schema before F2/F3 implementation; integrate and review actual result behavior. **Goal:** Keep saved preferences, tool calls, and actual searches in agreement.

**Your test:** “Only accounting jobs posted today” changes the search; preferences survive restart. Unsupported source filters are explained rather than silently ignored.

**Expected result to hand over from Stage 2:** Saved search preferences, actual filtered results, and evidence that users can change searches conversationally in both tested hosts.

## Stage 3 · Complete workflow

- [ ] **Worker A — W1:** Confirmed candidate facts + template → job-specific résumé/cover-letter source; preserve factual constraints. **Goal:** Produce relevant documents using the user’s real experience, without inventing qualifications.
- [ ] **Worker B — W2:** Isolated LaTeX compilation, bundled fonts/assets, failure handling, PDF layout checks. Use W1's agreed document contract. **Goal:** Turn document source into readable PDFs without users installing LaTeX or fixing compilation errors.
- [ ] **Worker C — W3:** Versioned GitHub documents + Google Sheet records; exact-version retrieval; safe handling of scraped text/formulas. **Goal:** Let users find the exact documents prepared for each job later, directly from their sheet.
- [ ] **Lead — W4:** Orchestrate checkpoints and retries; remove temporary files only after verified persistence; keep application submission separate. **Goal:** Make the full workflow recover from failures without losing documents or creating duplicate deliveries.

**Your test:** One real job → correct documents → private uploads → working sheet links → reopen the exact PDFs tomorrow. Re-running does not duplicate the delivery.

**Expected result to hand over from Stage 3:** One complete real-job example with truthful résumé/cover letter, readable PDFs, private saved versions, working sheet links, and a successful retry/retrieval check.

## Stage 4 · Pilot and release

| Owner | Goal — why this matters | Focus |
|---|---|---|
| Worker A | Keep the service running and make it recoverable if the server or an update fails. | Ubuntu staging, domain/TLS, restricted administration, rate/body limits, monitoring, database/key backup and restore, rollback. |
| Worker B | Prove ordinary users can install, reconnect, update, and leave the service without developer help. | Clean-machine and cross-host acceptance; reconnect, update, repair, uninstall, and data-deletion behavior. |
| Worker C | Protect users and their accounts when job content is hostile or services fail. | Independent security/reliability review: tenant isolation, quota failures, untrusted job instructions, unsafe URLs, formula injection, LaTeX execution. |
| Lead | Check that all the pieces deliver the promised experience for a real nontechnical person. | Integrate fixes and run the complete journey with a nontechnical pilot user. |

**Gate:** No unresolved critical defects; recovery and restore demonstrated; user finishes without help. Public launch is a separate deployment milestone, not a passing health check.

Security controls start with their affected feature; stage 4 verifies them together. Ubuntu staging can be prepared earlier to enable live OAuth testing.

**Expected result to hand over from Stage 4:** A pilot-tested release candidate, installation/support instructions, backup/restore and rollback evidence, and a clear list of remaining limits. Record the deployment decision separately.

## How parallel agents work

At each phase end, record: **Goal met? · What works · Evidence · What is blocked · What the next phase can use.** Expected results above are targets, not claims of completed work.

1. **Plan:** Lead selects unblocked tasks and fixes interfaces before dispatch.
2. **Assign:** Each task gets an ID, user-facing goal (why), expected result (what), dependencies, allowed files, input/output contract, acceptance tests, and explicit exclusions.
3. **Isolate:** One branch/worktree per task, e.g. `codex/O6-github-onboarding`, under `Documents/Launchpad/worktrees/`. Separate test databases; no production credentials.
4. **Implement:** Workers make small tested commits. Fresh task context includes only relevant code/contracts and prior findings.
5. **Review:** A different agent reviews the diff and evidence against the task contract; review uses an available worker slot.
6. **Integrate:** Lead merges/cherry-picks in dependency order, resolves conflicts, and runs combined checks. Never auto-merge solely because an agent reports success.
7. **Update:** Record the phase result, commit, test evidence, limitations, and next dependency; failed acceptance creates a focused follow-up task.

**File ownership:** Lead owns shared `app.py`, `store.py`, contracts/migrations, dependency locks, and integration wiring. Workers own assigned provider/adapter modules and tests. Split `providers.py` into provider modules before O5–O7; workers propose shared changes to the lead instead of racing to edit them.

**Done means:** focused commit + passing relevant tests + independent review + integrated checks. Mark evidence separately: **Local / Live provider / Clean machine / User acceptance**. Keep commits local until a push/PR is intentionally undertaken; never commit credentials or generated user data.

## Inputs that unblock live work

| Needed | Blocks |
|---|---|
| Ubuntu version/architecture, domain, secure SSH access | Live staging deployment and callback configuration |
| First two LLM hosts | Host acceptance matrix and installer validation |
| Provider app registrations/test accounts | Live authorization and provisioning; Google verification where required |
| Actual template, fonts/assets, sample CV | Document fidelity and compilation acceptance |

**Next action:** Run the [direct host test](direct-search.md) and record the result before resuming implementation. No filter or full-pipeline feature work before onboarding acceptance.

## Reference and document maintenance

Reviewed the auto-generated transcript of [Matt Pocock's AI coding workflow workshop](https://www.youtube.com/watch?v=-QFHIoCo-Ko): small vertical tasks and dependency tracking (~40–51 min), plus planner → isolated implementers → review → merger (~90–92 min). We adopt those workflow ideas; the stages and module boundaries above are specific to NightCrawler. No Sandcastle installation or particular agent model is required.

This file is the development-order source of truth. [Checklist](DEVELOPMENT-CHECKLIST.md) describes requirements; [launch status](LAUNCH-STATUS.md) records verified delivery. Update all affected status entries when a stage completes; archive superseded task details to avoid stale instructions.
