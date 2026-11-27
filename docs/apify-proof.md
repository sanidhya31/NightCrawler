# O2 · Connect Apify without copying keys

**Paused alternative.** The [direct host search test](direct-search.md) takes precedence. The earlier proposal used a NightCrawler-owned OAuth client. Users sign in at Apify and approve access. The backend keeps the grant. A live NightCrawler account connection remains unverified.

| Evidence checked | What it establishes |
|---|---|
| [Apify integration guide](https://docs.apify.com/integrations/integrate) | Apify supports OAuth for external services and lists an integrations contact. |
| [Authorization server metadata](https://console-backend.apify.com/.well-known/oauth-authorization-server) | The issuer publishes registration, authorization and token endpoints, S256 PKCE, authorization-code and refresh grants, and client metadata document support. |
| [Apify’s REST connector](https://docs.apify.com/integrations/power-automate) | Its connector requests `profile` for account details and `full_api_access` for Actor operations. The latter grants broad access. Explain that permission before consent. |
| [Apify CLI](https://github.com/apify/apify-cli/blob/master/CONTRIBUTING.md) and [MCP metadata](https://mcp.apify.com/.well-known/oauth-protected-resource) | Both identify this issuer. Test NightCrawler’s own registration and REST access before choosing settings for production. |

An operator can recheck discovery with `sh backend/proof/apify-discovery.sh` from the repository root. It reads public metadata only.

## Live acceptance procedure

1. Obtain the NightCrawler HTTPS callback and an authorized test account. Register a NightCrawler test client with the exact callback. Confirm with Apify which registration method and API resource apply to our backend if discovery alone is insufficient. Keep any client secret in backend configuration.
2. Start setup in a test user’s browser. Bind a random, expiring, single-use state and S256 verifier to that browser session, provider and callback. Open Apify consent requesting the approved permissions. Reject missing, duplicate, expired or mismatched state before code exchange.
3. On approval, exchange the code on the server using the same redirect and verifier. Verify account identity via the REST API. Encrypt returned credentials under the user’s account and check the status survives a restart. Suppress callback query strings and token bodies in logs. Repeat once with consent denied and check the user can retry.
4. Run one approved, low-cost search Actor on a minimal test input. Set a short timeout and Actor-appropriate item and spending limits. Poll the returned run to completion and read one dataset item. Record the Actor identifier, terminal status, item count and cost, excluding job data. [Actor API](https://docs.apify.com/integrations/integrate)
5. Record granted scopes, access lifetime and whether a refresh token was issued. If issued, exercise refresh and safely replace rotated credentials. Otherwise exercise reauthorization. Revoke access at Apify, check that the backend requests reconnection, then approve again and repeat identity verification.

**Handoff.** Public provider capabilities were checked on 27 November 2026. Client registration, consent, callback, encrypted persistence of an OAuth grant, refresh, revocation and the Actor run are pending. The team needs a registered staging callback, an authorized test account and a chosen Actor with a test budget. Record passed steps and redacted evidence here after the live test.
