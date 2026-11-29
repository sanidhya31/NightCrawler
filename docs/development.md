# NightCrawler development plan

**Order:** onboarding → conversational filters → complete workflow → pilot. The first release starts from a user request in a supported LLM host. Each phase must work with the NightCrawler VPS unavailable.

**Passed on 28 November 2026:** On the tested ChatGPT Plus web account, the user approved Apify OAuth. ChatGPT ran the configured LinkedIn Actor once and retrieved one job from its dataset. Apify Console confirmed success. The charge cap was $0.05. Exact billing was unavailable. [Live evidence and setup details](direct-search.md).

**Search:** Keep the working direct connection from ChatGPT web to Apify hosted MCP. Use the same search instructions across hosts and document their individual connection steps. Keep credentials outside model context and explain Apify’s full-account grant before consent. Limiting the visible tools does not narrow that grant. Reuse the existing test dataset during onboarding checks.

**Guided setup:** Start one NightCrawler setup with the user’s résumé and search preferences. Let the user confirm extracted facts and resume an interrupted setup. Ask for GitHub sign-in and consent when the user first saves an archive, and Google sign-in and consent when they first save a tracker. NightCrawler creates each resource once, remembers its verified owner and provider ID, and reuses it on retry, return visits and reconnection. The user’s provider setup is limited to signing in and approving access.

**Connector decision:** Try the existing hosted Composio connector first. Use a separate personal ChatGPT web account and synthetic files to verify both save paths without the personal VPS. Check the permissions displayed at consent and the retention and deletion terms for the actual connection before using real résumés. Keep the existing managed connector and its deployment package available if the hosted route cannot meet acceptance. Keep document downloads and CSV export as pilot fallbacks.

**Existing work:** Preserve the Python/SQLite onboarding foundation, tests, CI, managed archive connector and legacy pipeline. The working search path uses the host’s direct Apify connection.

## 1. Onboarding

O2 passed. O5 passed the web page restart check. A fresh tab and new chat retrieved the prior row without consent. Browser-process restart, expiry, revocation and reconnect remain separate checks. Reuse the same dataset.

| Task | Goal | Expected result | Acceptance check |
|---|---|---|---|
| O2 · Passed | Search through chat without keys | One LinkedIn job returned through Apify | ChatGPT Plus web consent, one capped Actor run and one dataset row in chat with no VPS dependency. |
| O5 | Resume search access | Clear restart, expiry and reconnect behavior | Restart and read the same dataset. After actual expiry observe refresh or sign-in. Separately revoke, verify access fails, reconnect and reread. |
| O6 | Give the user a private archive | First archive save triggers GitHub consent through the hosted connector, then creates and binds one private repository | On a separate personal ChatGPT web account, verify private visibility and owner. Save a synthetic PDF, capture its full commit SHA, read at that SHA and compare bytes. Retry setup and save and confirm the same repository ID, path and branch head. |
| O7 | Give the user a working tracker | First tracker save triggers Google consent through the hosted connector, then creates and binds one spreadsheet | In the same test account, create a tracker, write and read a fixed synthetic row, then reopen and retry using the same spreadsheet ID without adding a duplicate row. |
| O8 | Reuse the search instructions across hosts | Separate evidence for ChatGPT desktop and Claude | On desktop reopen the web dataset. On Claude verify browser approval and a dataset read. Record plan, permissions and limits. |
| O9 | Make setup easy for a first-time user | One guided flow with provider consent only when a save needs it | A nontechnical user supplies their résumé and preferences up front and completes each save with browser sign-in and consent. |
| O10 | Save the user’s choices | A resumable profile and confirmed résumé available without the VPS | Interrupt setup, resume as the same user and recover confirmed facts and preferences. |

**Handoff:** Record the host, account plan, actual permissions, data retention, provider resource IDs, exact file version and retry evidence. Record what remains unverified in [launch status](LAUNCH-STATUS.md). The [managed connector runbook](github-distribution.md) preserves the existing deployment path.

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
