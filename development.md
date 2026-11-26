# NightCrawler · Development Plan

> **Order:** Automated onboarding → conversational filters → complete workflow → pilot release.
> **Method:** One coordinating agent + up to three parallel workers. Small tasks, isolated branches, independent review, tested integration.

**Updated:** 26 November 2026 · **State:** Planning; next coding wave not started.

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

| Task | Owner | Deliverable / acceptance |
|---|---|---|
| O1 | Lead | Define user/session model, DB migrations, provider lifecycle, resource IDs, errors, and API/MCP contracts. Specify account-sharing rules rather than blindly extending current uniqueness constraints. |
| O2 | Worker A | Prove Apify client registration and authorization with an authorized test account. Record permissions, refresh/reconnect behavior, and a small Actor run. No guessed endpoints. |
| O3 | Worker B | Check GitHub App and Google registration requirements, scopes, callbacks, and verification requirements; document operator steps. |
| O4 | Worker C | Establish CI baseline and tests for isolation, expired sessions, invalid callbacks, and secret redaction. |

**Parallel:** O2–O4 can research/test independently while O1 defines contracts. Integration implementation waits for O1 and the relevant provider proof.

**Prerequisite for live OAuth:** Prepare minimal secure HTTPS staging and registered callback URLs before O2’s live test. Until those inputs are available, continue contracts and local tests; do not mark the live gate passed. O4 can draft future callback cases, but merge tests alongside their implementation so the shared CI baseline stays green.

**Gate:** One host-neutral client can start/resume setup; one real provider authorization completes through to persisted status. Resolve any unsupported authentication assumption before expanding it.

### 1B · Connect all three services in parallel

| Owner | Task | Must demonstrate |
|---|---|---|
| Worker A | O5 · Apify onboarding | Authorize → verify usable search access → reconnect/disconnect; one user's allowance and credentials stay isolated. |
| Worker B | O6 · GitHub onboarding | Authorize → create private repo → upload/read a test file; retry does not duplicate repositories. |
| Worker C | O7 · Google onboarding | Authorize → create sheet → write/read a test row; retry does not duplicate sheets. |
| Lead | Integrate | Wire routes, state transitions, migrations, credential lifecycle, and recovery into one resumable journey. |

**Gate:** Real connections work, permission denial is recoverable, and the user never handles an API key. Provider credentials stay on the backend and out of LLM context.

### 1C · Make setup usable

| Owner | Task | Must demonstrate |
|---|---|---|
| Worker A | O8 · MCP and host adapters | Setup tools work in the first host, then a second distinct host using the same backend; publish only tested compatibility. |
| Worker B | O9 · Installer | Install/register, update, repair, uninstall on clean macOS and Windows machines without Python/Git/LaTeX; handle signing/notarization requirements. |
| Worker C | O10 · Guided onboarding | Resume after interruption; import CV; confirm extracted facts; choose/default a template; display connection status clearly. |
| Lead | Integrate | Connect actual tools, setup screens, installer, and backend; move completed setup beyond the current permanent `ready: false`. |

**Dependency:** O8–O10 may build against frozen contracts earlier, but stage completion requires O5–O7 live tests.

**Your first test:** Install → connect accounts → confirm profile/template → see private repo and sheet ready. No developer assistance. This is setup readiness, not proof of the complete document pipeline.

## Stage 2 · Conversational filters

- [ ] **Worker A — F1:** Validate and persist roles, location, language, experience, freshness, remote preference, and volume.
- [ ] **Worker B — F2:** Apply those settings to provider queries and ranking; distinguish unavailable filters and source failures from zero matches.
- [ ] **Worker C — F3:** Test conversational tool calls and changes across the two validated hosts.
- [ ] **Lead:** Freeze F1's schema before F2/F3 implementation; integrate and review actual result behavior.

**Your test:** “Only accounting jobs posted today” changes the search; preferences survive restart. Unsupported source filters are explained rather than silently ignored.

## Stage 3 · Complete workflow

- [ ] **Worker A — W1:** Confirmed candidate facts + template → job-specific résumé/cover-letter source; preserve factual constraints.
- [ ] **Worker B — W2:** Isolated LaTeX compilation, bundled fonts/assets, failure handling, PDF layout checks. Use W1's agreed document contract.
- [ ] **Worker C — W3:** Versioned GitHub documents + Google Sheet records; exact-version retrieval; safe handling of scraped text/formulas.
- [ ] **Lead — W4:** Orchestrate checkpoints and retries; remove temporary files only after verified persistence; keep application submission separate.

**Your test:** One real job → correct documents → private uploads → working sheet links → reopen the exact PDFs tomorrow. Re-running does not duplicate the delivery.

## Stage 4 · Pilot and release

| Owner | Focus |
|---|---|
| Worker A | Ubuntu staging, domain/TLS, restricted administration, rate/body limits, monitoring, database/key backup and restore, rollback. |
| Worker B | Clean-machine and cross-host acceptance; reconnect, update, repair, uninstall, and data-deletion behavior. |
| Worker C | Independent security/reliability review: tenant isolation, quota failures, untrusted job instructions, unsafe URLs, formula injection, LaTeX execution. |
| Lead | Integrate fixes and run the complete journey with a nontechnical pilot user. |

**Gate:** No unresolved critical defects; recovery and restore demonstrated; user finishes without help. Public launch is a separate deployment milestone, not a passing health check.

Security controls start with their affected feature; stage 4 verifies them together. Ubuntu staging can be prepared earlier to enable live OAuth testing.

## How parallel agents work

1. **Plan:** Lead selects unblocked tasks and fixes interfaces before dispatch.
2. **Assign:** Each task gets an ID, objective, dependencies, allowed files, input/output contract, acceptance tests, and explicit exclusions.
3. **Isolate:** One branch/worktree per task, e.g. `codex/O6-github-onboarding`, under `Documents/Launchpad/worktrees/`. Separate test databases; no production credentials.
4. **Implement:** Workers make small tested commits. Fresh task context includes only relevant code/contracts and prior findings.
5. **Review:** A different agent reviews the diff and evidence against the task contract; review uses an available worker slot.
6. **Integrate:** Lead merges/cherry-picks in dependency order, resolves conflicts, and runs combined checks. Never auto-merge solely because an agent reports success.
7. **Update:** Record commit, test evidence, limitations, and next dependency; failed acceptance creates a focused follow-up task.

**File ownership:** Lead owns shared `app.py`, `store.py`, contracts/migrations, dependency locks, and integration wiring. Workers own assigned provider/adapter modules and tests. Split `providers.py` into provider modules before O5–O7; workers propose shared changes to the lead instead of racing to edit them.

**Done means:** focused commit + passing relevant tests + independent review + integrated checks. Mark evidence separately: **Local / Live provider / Clean machine / User acceptance**. Keep commits local until a push/PR is intentionally undertaken; never commit credentials or generated user data.

## Inputs that unblock live work

| Needed | Blocks |
|---|---|
| Ubuntu version/architecture, domain, secure SSH access | Live staging deployment and callback configuration |
| First two LLM hosts | Host acceptance matrix and installer validation |
| Provider app registrations/test accounts | Live authorization and provisioning; Google verification where required |
| Actual template, fonts/assets, sample CV | Document fidelity and compilation acceptance |

**Next action:** Begin O1–O4 after this planning checkpoint. No filter or full-pipeline feature work before onboarding acceptance.

## Reference and document maintenance

Reviewed the auto-generated transcript of [Matt Pocock's AI coding workflow workshop](https://www.youtube.com/watch?v=-QFHIoCo-Ko): small vertical tasks and dependency tracking (~40–51 min), plus planner → isolated implementers → review → merger (~90–92 min). We adopt those workflow ideas; the stages and module boundaries above are specific to NightCrawler. No Sandcastle installation or particular agent model is required.

This file is the development-order source of truth. [Checklist](docs/DEVELOPMENT-CHECKLIST.md) describes requirements; [launch status](docs/LAUNCH-STATUS.md) records verified delivery. Update all affected status entries when a stage completes; archive superseded task details to avoid stale instructions.
