# NightCrawler development plan

**Order:** onboarding → conversational filters → complete workflow → pilot. The first release starts from a user request in a supported LLM host. Each phase must work with the NightCrawler VPS unavailable.

**Passed on 28 November 2026:** On the tested ChatGPT Plus web account, the user approved Apify OAuth. ChatGPT ran the configured LinkedIn Actor once and retrieved one job from its dataset. Apify Console confirmed success. The charge cap was $0.05. Exact billing was unavailable. [Live evidence and setup details](direct-search.md).

**Architecture decision:** Use the host’s direct connection to Apify hosted MCP for search. Keep one set of search instructions for ChatGPT and Claude. Give each host its own connection steps. Keep credentials outside model context. Explain Apify’s full-account permission before consent. Selecting four tools limits the tools presented to the model, not the OAuth grant.

**Existing work:** Keep O1’s Python/SQLite invitations, sessions and authorization state, O4’s tests and CI, and the legacy pipeline. They are optional backend assets. Retire the planned NightCrawler Apify client registration, VPS callback, token custody/refresh, search proxy and staging deployment from the search path. O2’s direct search proof replaces the backend proof. Redesign O5–O10 around host authorization, user-owned resources and setup without a mandatory server. Retain O3’s [provider research](provider-registration.md) as input to live tests.

## 1. Onboarding

O2 passed. O5 passed the web page restart check: a fresh tab and new chat retrieved the prior row without consent. Browser-process restart, expiry, revocation and reconnect remain separate checks. Reuse the same dataset.

| Task / owner | Goal | Expected result | Acceptance check |
|---|---|---|---|
| O2 · A · Passed | Search through chat without keys | One LinkedIn job returned through Apify | ChatGPT Plus web consent → one capped Actor run → one dataset row in chat, without NightCrawler |
| O5 · A | Resume search access | Clear restart, expiry and reconnect behavior | Restart and read the same dataset. After actual expiry observe refresh or sign-in. Separately revoke, verify access fails, reconnect and reread. |
| O6 · B | Give the user a private archive | Publish the managed NightCrawler Archive connection so separate personal ChatGPT accounts can install and approve GitHub access. | In ChatGPT web, approve access, create a private repo, save and read a file at its SHA, retry without duplicates, and verify access isolation. |
| O7 · C | Give the user a working tracker | Test a host Google connection with Sheets write access | With VPS offline, create a sheet, write and read a fixed cell, then retry and reopen the same sheet. |
| O8 · A | Reuse the search instructions across hosts | Separate evidence for ChatGPT desktop and Claude | On desktop reopen the web dataset. On Claude verify browser approval, a bounded search and returned rows. Record plan, permissions and limits. |
| O9 · B | Make setup easy for a first-time user | A short guide or packaged setup where needed | A nontechnical user connects from a clean setup using only the guide, understands consent and sees a result without keys, terminal commands or developer help. |
| O10 · C | Save the user's choices | A resumable profile and confirmed CV/template available without the VPS | Interrupt setup, resume, confirm extracted facts and template, then reopen both as the same user. |

**Handoff:** Record which host, account permissions and setup steps worked. O6 has a local managed connector. Track hosted and personal-account acceptance in the [deployment and review runbook](github-distribution.md). O7 still needs a live provider-hosted write test from [the connection record](provider-registration.md).

## 2. Conversational filters

| Task / owner | Goal | Expected result | Acceptance check |
|---|---|---|---|
| F1 · A | Remember search choices | Validated preferences for role, location, language, experience, freshness, remote work and volume | Change preferences in chat and recover them after restart with VPS unavailable. |
| F2 · B | Return jobs that match the request | Map supported filters to the current Actor schema and deduplicate results | Compare inputs and results for “accounting jobs posted today.” Distinguish an unsupported filter, zero matches and provider failure. |
| F3 · C | Keep search behavior consistent | Shared examples for each tested host | Repeat the same request and edit on both hosts. Check effective filters and spend limits. |

**Handoff:** A saved preference change demonstrably changes the next search.

## 3. Complete workflow

| Task / owner | Goal | Expected result | Acceptance check |
|---|---|---|---|
| W1 · A | Tailor truthful documents | Résumé and cover-letter source using confirmed facts | Compare both against the CV and job. Flag missing facts for confirmation. |
| W2 · B | Produce PDFs without depending on the VPS | Test host rendering or an isolated packaged local renderer with bundled fonts and assets | Using a real template on a clean machine, compile both PDFs offline from the VPS, inspect layout and handle a failed compile without user tooling setup. |
| W3 · C | Find the exact documents later | Private versioned GitHub files linked from a Google Sheet | Reopen the exact PDFs next day. Verify job text is written as plain data and links stay private. |
| W4 · Lead | Recover interrupted work | A user-triggered workflow with saved checkpoints | Interrupt after upload and resume without another paid search or duplicate delivery. Clean up after verifying persistence. Keep submission a separate user decision. |

**Handoff:** One real job produces retrievable documents and a tracker entry with the VPS unavailable throughout.

## 4. Pilot

| Task / owner | Goal | Expected result | Acceptance check |
|---|---|---|---|
| P1 · A | Recover from interruptions | Tested recovery and rollback instructions | Simulate an unavailable provider, exhausted allowance and interrupted update. Restore access and previously saved work. |
| P2 · B | Let users maintain their setup | Tested update, repair, disconnect and removal steps | Complete each on supported clean machines. Verify the user's data-deletion choices. |
| P3 · C | Protect users and control costs | Independent review of permissions, data handling and spend controls | Check account isolation, untrusted job text, URLs, sheet formulas and document compilation. Confirm consent and spending bounds. |
| P4 · Lead | Decide whether to release | Pilot evidence and a list of supported hosts and limits | A nontechnical user completes setup → search → documents → retrieval without help or the VPS. Resolve critical defects before release. |

**Handoff:** Record the pilot result and release decision. Unattended scheduling and automatic applications remain outside the first release.

## How parallel agents work

At each phase end, record: **Goal met? · What works · Evidence · What is blocked · What the next phase can use.** Expected results above are targets, not claims of completed work.

1. **Plan:** Lead selects unblocked tasks and fixes interfaces before dispatch.
2. **Assign:** Each task gets an ID, user-facing goal (why), expected result (what), dependencies, allowed files, input/output contract, acceptance tests, and explicit exclusions.
3. **Isolate:** One branch/worktree per task, e.g. `codex/O6-github-onboarding`, under `Documents/Launchpad/worktrees/`. Separate test databases; no production credentials.
4. **Implement:** Workers make small tested commits. Fresh task context includes only relevant code/contracts and prior findings.
5. **Review:** A different agent reviews the diff and evidence against the task contract; review uses an available worker slot.
6. **Integrate:** Lead merges/cherry-picks in dependency order, resolves conflicts, and runs combined checks. Never auto-merge solely because an agent reports success.
7. **Update:** Record the phase result, commit, test evidence, limitations, and next dependency; failed acceptance creates a focused follow-up task.

Lead owns shared contracts and integration. Assign each worker separate files and tests. Keep commits local until an intentional push. Label local tests, live provider checks and user trials separately. Track milestones in the [checklist](DEVELOPMENT-CHECKLIST.md) and evidence in [launch status](LAUNCH-STATUS.md).
