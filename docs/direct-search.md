# Job search without the NightCrawler server

**Recommended for ChatGPT Plus web following the live search below.** Connect the user's LLM host directly to [Apify hosted MCP](https://docs.apify.com/mcp). Ship the search instructions with the skill so startup, permissions and search settings can work while the VPS is offline. Keep existing code and pause the proposed VPS search integration.

| Who | Responsibility |
|---|---|
| Apify | Host the MCP service, present consent, execute the Actor, meter usage and store run results. |
| LLM host and user | Add or enable the Apify connector, select Connect, sign in on Apify and approve its permissions. Allow tool execution if the host asks. The host manages OAuth outside model context. Verify exact clicks on the selected host. |
| NightCrawler skill | Turn the request into a public job search, choose the configured Actor, apply approved limits, follow the same run to completion and summarize returned jobs. Report failures and empty datasets accurately. |
| Custom code | No NightCrawler search server is required by this design. Host-specific installation and any deterministic mapping or mandatory spend enforcement beyond host/provider controls need validation. Skill instructions alone cannot enforce an account-wide spending limit. |

## Evidence collected on 27 November 2026

From a standalone client, with no NightCrawler API calls, initialized Apify MCP 0.23.0 over HTTPS, listed tools and called public fetch-actor-details for curious_coder/linkedin-jobs-scraper. The protected run-tools endpoint returned HTTP 401 without authorization. No account access, execution or charge. This proves discovery independently of NightCrawler. The end-user host and offline search test remain open.

The [selected Actor](https://apify.com/curious_coder/linkedin-jobs-scraper) matches the configured LinkedIn source. Its live input schema accepts urls and scrapeCompany. The legacy fetcher sends count, absent from the live schema. Use one public search URL, disable company enrichment, inspect the current schema and pass run limits separately. The live tool reported Free-plan pricing of $0.002 per result plus $0.00005 per Actor-start event (minimum one, scales with memory). Recheck pricing before consent. Other existing sources, Indeed and XING, have separate Actors and schemas. Their [Indeed](https://apify.com/borderline/indeed-scraper/pricing) and [XING](https://apify.com/shahidirfan/xing-jobs-scraper/pricing) prices do not apply to the LinkedIn proof. Arbeitnow is a separate legacy HTTP source.

## Host checks

ChatGPT web is the first host. Check the active workspace plan, its **Plugins → Add → Add custom MCP server** control, OAuth consent and the scanned run and dataset tools. [OpenAI](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) documents full MCP for Business and Enterprise/Edu on web with workspace permissions, and read/fetch for Pro. [Apify](https://blog.apify.com/chatgpt-mcp/) reports broader availability including Free and syncing to desktop. The tested Plus account passed on web. Desktop execution needs its own check. Test desktop by reopening the same dataset without starting another Actor.

Claude compatibility is pending testing. Both hosts use the same search instructions and spending bounds below. Only connection steps and permission prompts belong in host-specific instructions.

## ChatGPT Plus web result · 28 November 2026

The operator approved Apify in the browser. ChatGPT initially displayed a connection warning, but plugin Settings showed the primary account connected using OAuth. Check Settings before repeating consent. The grant requested full API access despite the four-tool selection.

From ChatGPT, one LinkedIn Actor run completed in about eight seconds with a $0.05 charge limit, a 90-second timeout and one result requested. Apify Console confirmed success and one item. ChatGPT retrieved the dataset row and returned a senior accountant vacancy at CBRE in Frankfurt. The account showed $0.00 usage against $5.00 before the run. The exact billed amount was unavailable in the tool response. The path used only ChatGPT and hosted Apify. The undeployed NightCrawler backend was outside the path. In a later check, a newly opened ChatGPT web page and fresh chat retrieved the existing CBRE Frankfurt row with get-dataset-items, without another consent prompt or Actor run. The path excluded the undeployed VPS backend. This was a web page restart within the same browser profile. Browser process restart, desktop restart and actual token expiry/refresh remain unverified.

## Live acceptance

1. Record the chosen app, version/plan and available connector controls. Use a setup with no route to NightCrawler, including at startup. Never put credentials in chat. Connect Apify using browser consent and confirm the host exposes fetch-actor-details, call-actor, get-actor-run and get-dataset-items. Configure these tools on the hosted endpoint as needed.
2. After budget approval, request one accounting job in Germany. Start exactly one run with callOptions.maxTotalChargeUsd set to the approved charge, maxItems 1 and a short timeout. Confirm the selected tool and pricing model support the charge bound before execution. No automatic retries. Keep the run ID if the tool times out.
3. Poll that run and read its default dataset. Check the job title, company and posting URL against the actual returned row. Record status, row count and billed amount. A successful empty run does not prove delivery of a job.
4. Restart the host with NightCrawler still unreachable. Reopen the same dataset without another paid run. Record whether consent survives. On actual access-token expiry, repeat this read and observe refresh or sign-in. Separately revoke the test grant, confirm reads fail, reconnect in the browser and repeat. Revocation alone does not establish expiry behavior.
5. If the host cannot satisfy the requirements, test a packaged local tool on a clean computer, including browser authorization, protected local credential storage, restart and the same capped run. Apify's documented local stdio example requires an API token. It does not establish that a keyless packaged alternative works.

## VPS inventory

The onboarding foundation needs its backend for invitations, sessions, setup status and admin-managed Apify credential assignment. The legacy search scripts use local credentials and call Apify directly. GitHub uploads, Google Sheets and document rendering still use the legacy machine's setup. Their planned hosted replacements would depend on the VPS and have not been implemented. This decision affects job search only.
