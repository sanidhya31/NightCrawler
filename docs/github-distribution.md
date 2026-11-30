# NightCrawler Archive deployment and review

The council selected hosted Composio as the first onboarding test. See the [live test record and runbook](composio-onboarding.md). The managed connector and the work below remain available as a fallback.

## Evidence from 29 November 2026

| Check | Evidence |
|---|---|
| Private archive, exact SHA and retry | Local tests with simulated GitHub verify creation, binary and UTF-8 round trips, historical reads, duplicate-safe setup/save, and retry after lost creation or write responses. |
| Unrelated repositories | Local tests verify no content calls on a same-name collision or ID replacement. A durable creation nonce recovers lost create acknowledgments. Later operations use the bound GitHub repository ID. Privacy and ownership are rechecked before each write and before returning a read. GitHub's public API returned 200 for unauthenticated commit and content GETs addressed by a public repository ID. Private PUT by repository ID is pending. |
| OAuth and isolation | Local HTTP tests run real FastMCP handlers with simulated GitHub endpoints. Two users share one ChatGPT-side OAuth client registration and receive different grants. The tests verify discovery, exact redirects, S256 on both legs, resource checks, one-use code and state, claimed issuer, grant encryption, restart, expiry, local and provider-side revocation, and no cross-account file access. |
| Review | An independent reviewer reproduced the original focused tests and found two races. The code now serializes the same OAuth callback state and rechecks repository ownership and visibility. Regression coverage includes both races and two grants under one OAuth registration. |
| Deployment package | All 51 tests passed from a fresh Python 3.12.16 locked install. Production Linux x86-64 dependencies passed hash verification. Uvicorn started on loopback with fixture settings and served health, discovery, privacy, and the exact domain challenge. An unauthenticated MCP POST returned 401. The Render Blueprint and CI YAML parsed. Docker was unavailable locally, so the image build and startup are configured to run in CI when the connector branch is pushed. ZIP generated locally with a fixture origin. The manifest and portable MCP fields validated against Agent Plugins 1.0.0. Its generic MCP schema excludes OpenAI's documented server-level auth extension. The package includes that extension as documented for the OpenAI portal, where validation remains pending. |
| Provider and host acceptance | No live GitHub OAuth, private write, hosted restart, portal scan, publication, or second-personal-account acceptance has run. The direct Apify flow was left as recorded in [direct-search.md](direct-search.md). |

The S256 GitHub OAuth App grant requires GitHub's broad `repo` scope. NightCrawler's authorization service issues a separate token for scope `archive` and audience `/mcp` on the chosen HTTPS origin. Only that service holds the encrypted GitHub grant. A GitHub OAuth App normally supplies no refresh token. The connector expires the session after 30 days and then requires browser reconnect. Disconnect and GitHub grant revocation were tested locally against simulated services. GitHub's write API has no atomic condition requiring private visibility, so users should keep the archive private throughout writes. A failure of the privacy or identity checks stops the archive operation.

## 1. Set up the operator account and deployment

1. Use an operator-controlled hostname such as `archive.<owned-domain>`, the verified publisher's display name, and an active support email. Confirm control of DNS. Keep the origin stable after OpenAI registration. Published endpoint changes require OpenAI support.
2. In the Render workspace, authorize the GitHub integration for `sanidhya31/NightCrawler` and use `render.yaml` from the connector branch. Inspect the checkout and obtain approval before creating the paid service. The public estimate is **US$7.25/month** for the Frankfurt 0.5 CPU, 512 MB service and its 1 GB disk. Confirm the total with the actual workspace, taxes and usage. The disk mounts at `/var/data`. Keep one service instance and one worker.
3. In GitHub **Settings → Developer settings → OAuth Apps → New OAuth App**, register **NightCrawler Archive** in the operator's account. Set **Homepage URL** to `https://archive.<owned-domain>/` and **Authorization callback URL** to `https://archive.<owned-domain>/auth/callback`. Leave device flow disabled. Configure Render with the client ID and client secret in its protected environment panel. End users authorize this registration through GitHub.
4. Set the remaining protected Render values as listed below. Use Render's custom domain setup for the chosen hostname, add the exact DNS record it provides, and confirm HTTPS. Verify `/health`, OAuth discovery, and all four public information URLs before connecting the portal. The first provider test uses an operator-approved harmless text file.

| Setting | Value |
|---|---|
| `NIGHTCRAWLER_PUBLIC_ORIGIN` | Exact HTTPS origin, without `/mcp` |
| `NIGHTCRAWLER_PUBLISHER` | Verified individual or business display name |
| `NIGHTCRAWLER_SUPPORT_EMAIL` | Active support mailbox |
| `GITHUB_OAUTH_CLIENT_ID` and `GITHUB_OAUTH_CLIENT_SECRET` | Enter the registered OAuth App credentials directly in Render |
| `NIGHTCRAWLER_JWT_KEY` | Generate 32 random bytes as 64 hex characters in a protected terminal |
| `NIGHTCRAWLER_ENCRYPTION_KEY` | Generate an independent Fernet key in a protected terminal |
| `OPENAI_DOMAIN_CHALLENGE` | Set after the portal issues the exact plain-text challenge |
| `NIGHTCRAWLER_CHATGPT_CALLBACK` | Leave unset when the portal shows `https://chatgpt.com/connector_platform_oauth_redirect`. If the portal shows a callback-specific URL, add that exact URL. |

For operator use, `python -c "from secrets import token_hex; print(token_hex(32))"` produces the signing key and `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` produces the encryption key. Preserve both independently of the deployment and disk. Keep both keys and provider secrets out of chat, the ZIP, deployment logs, and source control. Restore encrypted storage with its original keys or plan a reconnect. Render retains disk snapshots for seven days. If an archive name is already occupied, resolve the conflict without altering or adopting an unverified repository. [Render pricing](https://render.com/pricing) · [Custom domains](https://render.com/docs/custom-domains) · [Persistent disks](https://render.com/docs/disks) · [GitHub OAuth registration](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app)

## 2. Connect the OpenAI draft and run review cases

- Use an **OpenAI global-residency project** under a verified individual or business publisher. The operator needs **Apps Management Write** or organization ownership. OpenAI's review guidelines prohibit plugins that primarily act as unofficial third-party connectors, including pass-through layers. The submission should accurately show NightCrawler's application archiving workflow and disclose the GitHub dependency and broad grant. OpenAI decides whether this offering qualifies.
- Build the ZIP from the repository root using `python3 plugin/package.py --origin https://archive.<owned-domain> --publisher "Verified display name" --support-email support@<owned-domain> --output /tmp/nightcrawler-archive.zip`. The ZIP contains one HTTPS MCP server, the public listing, an onboarding skill, an icon and five positive and three negative review cases.
- In [OpenAI Plugins](https://platform.openai.com/plugins), upload the ZIP under the verified identity. Connect the draft as a remote OAuth server. It uses discovery and Dynamic Client Registration with no client secret on the OpenAI side. Copy the domain token into `OPENAI_DOMAIN_CHALLENGE`. Confirm that `/.well-known/openai-apps-challenge` on the exact hostname serves only that token, then authorize and scan. Capture the exact portal error if the package/auth extension or callback is rejected.
- Use a dedicated GitHub reviewer test account with sample files. Verify the reviewer can sign in without requiring the operator to approve MFA or email/SMS challenges. Store reviewer sign-in details only in the portal's private **Review details** field. Leave the unrelated repository collision fixture in a separate test account.
- Run the eight review cases before submitting. Record a reviewer-accessible video on the deployed connection. Add it to the package with `--demo-url https://...` or enter it in the portal. Review the service's privacy and terms copy as the publishing identity before attesting. Submit for review and publish only with explicit approval. [OpenAI submission guide](https://developers.openai.com/plugins/deploy/submission) · [Remote review requirements](https://developers.openai.com/plugins/deploy/app-review) · [Plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines) · [MCP authentication](https://developers.openai.com/plugins/build/auth)

### Walkthrough script

1. Show a clean ChatGPT web account and the plugin listing. Install the connection, choose the dedicated GitHub account and show the permission screen. Hide any authorization code, credential, and account recovery details.
2. Run setup. Show the private badge in GitHub and the returned repository ID in the chat. Save `proof.txt` with the exact UTF-8 text `NightCrawler archive proof` and no newline.
3. Capture the complete SHA and open the saved permalink. Read the same version with the tool. In a new chat repeat the read. Show the same SHA and exact text.
4. Repeat setup and save. Show the same repository ID, `created=false`, `changed=false` and unchanged branch head.
5. Show denial, cross-user lookup with the first account's SHA, and the unrelated-name collision from the negative cases. Demonstrate that denial and collision create no archive files and the cross-user call returns no other account's data.

### Tool scan notes

| Tool | Annotations and behavior |
|---|---|
| `archive_setup` | A write that creates one private repository. Safe to retry. The scope is the connected personal account. |
| `archive_save` | A write that can replace current contents. It preserves the old commit and makes no new commit for identical bytes. Annotated destructive because it can overwrite the current file. |
| `archive_read` | Read-only. Looks up a file at the full SHA in the authenticated account's bound private archive. |

The repository ID in setup and save responses identifies the archive across retry. The commit permalink is scoped to the specific file and version. Tool inputs have no account, repository, or credential selector.

## 3. Record live acceptance after publication

On a separate personal **ChatGPT web** account, install from the public listing. Complete authorization, setup, save, exact read, and duplicate-safe retry via chat while the personal VPS is outside the workflow. Use a different GitHub account to confirm archive isolation. Repeat a read after a managed redeploy to prove the disk and keys survive. Track denied and revoked access separately.

| Evidence field | Required record |
|---|---|
| Host and account | Date/time, ChatGPT web account plan, plugin listing or ID, reviewer vs unrelated personal account |
| Consent | Account selection, scope shown and approved, any extra action needed |
| Private repo | Owner agrees with signed-in GitHub user, numeric repository ID, private badge or API visibility |
| Save/read | Exact path, complete commit SHA, private permalink, exact UTF-8 comparison or byte digest |
| Retry | Creation flag, changed flag, same repo ID, same branch head before and after |
| Isolation | Different GitHub owners, separate repository IDs, other owner's SHA reveals no data |
| Restart/revoke | Managed service redeploy opens the same version, revocation fails closed, reconnect returns the same archive |

A passing local suite or recorded video does not establish the required second-account acceptance. Workspace-only distribution does not reach unrelated personal accounts. Complete the public listing and repeat the full second-account test. [OpenAI publication and discovery](https://developers.openai.com/plugins/deploy/app-review#publication-and-distribution)
