# Connecting GitHub and Google

Stage 1A, O3 · 27 November 2026 · Official documentation checked. Live account approval, resource creation and recovery remain untested. Both services support the intended operations. Each user approves access on the provider's own website.

## Direct connections in ChatGPT web · 29 November 2026

**GitHub live check.** The installed GitHub plugin read the NightCrawler README and returned its heading. Its available actions did not include creating a private repository. In Plugins → Add → Add custom MCP server, GitHub’s official hosted endpoint (`https://api.githubcopilot.com/mcp/`) showed a preconfigured OAuth client. The form suggested extra permissions including packages and notifications. The check ended before authorization.

**GitHub next test.** GitHub lists repository creation, file write and file read tools. Ask permission for the test account’s `repo` scope, which extends to other accessible private repositories. Request only that scope and check the provider’s actual consent screen. Stop if it requires more. After approval, create one private repo, verify owner and visibility, write a harmless file and read it at its commit. Repeat the request with the same owner, name and path. Verify the same repository ID and unchanged file history. [GitHub hosted server and tool definitions](https://github.com/github/github-mcp-server)

**Google live inspection.** The ChatGPT form for `https://sheetsmcp.googleapis.com/mcp/v1` showed spreadsheet-wide scopes and no preconfigured client or dynamic registration. No Google grant or tracker write was tested.

**Google next test.** The operator needs a registered Google OAuth client for ChatGPT’s callback. Validate that setup can be made available to users through browser consent alone. Sheets MCP can read and write a fixed range. Creating a spreadsheet is a separate Drive MCP action. Try the same app identity for both and request only `https://www.googleapis.com/auth/drive.file`. This permits creating files and reading, editing or deleting files the app created or the user explicitly selected. All three tool references list this scope. Obtain separate approval before connecting either service. Verify one private tracker ID and the same row after a retry. [Tool catalogue](https://developers.google.com/workspace/guides/mcp-server-tools) · [Create file](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/create_file) · [Write cells](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/update_values) · [Read cells](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/get_values)

## Earlier backend registration research

The following notes describe the earlier server-based proposal. The current onboarding tests use provider-hosted endpoints.

## GitHub — a private archive in the user's personal account

1. **Operator setup.** Register a GitHub App that other personal accounts can install. Set the homepage, register the backend's exact HTTPS authorization callback and enable user authorization during installation. Store the client secret on the server. Request repository creation (write) and contents (write). GitHub grants the app access to repositories it creates. These permissions cover personal archive creation and ordinary document uploads. [Registration](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app) · [Permission changes](https://github.blog/changelog/2026-10-13-github-app-improvements-for-least-privilege-and-management/)
2. **User approval.** Open GitHub from NightCrawler, sign in or sign up, select the personal account, install the app and authorize it to act for the user. Use the most limited installation selection the UI offers. During the pilot check the experience on an account with zero repositories. Public availability to other account owners is a registration setting. Marketplace publication is optional. [Installation and authorization](https://docs.github.com/en/apps/using-github-apps/authorizing-github-apps)
3. **Backend action.** Validate single-use state tied to the initiating user. Exchange the authorization code server-side. Verify the installation and its personal account owner against the authenticated GitHub user. With the user access token, call `POST /user/repos` with `private: true` and verify the returned owner ID and privacy before any upload. Save the repository ID and installation ID for this NightCrawler user. Write a harmless file using the Contents API and read it back at its commit SHA. [Create repository](https://docs.github.com/en/rest/repos/repos?apiVersion=2026-03-10#create-a-repository-for-the-authenticated-user) · [Contents API](https://docs.github.com/en/rest/repos/contents#create-or-update-file-contents)

## Google — a tracker in the user's own Drive

1. **Operator setup.** In a Google Cloud project, enable the Sheets API. Configure branding, support contact, audience and data access. For a pilot outside your Workspace organization, choose External, select Testing and add designated test accounts. Create a Web application OAuth client and register the exact HTTPS callback. Keep the client secret on the backend. [Consent configuration](https://developers.google.com/workspace/guides/configure-oauth-consent) · [Web server authorization](https://developers.google.com/identity/protocols/oauth2/web-server)
2. **User approval.** The user chooses their Google account and grants file access. Request `https://www.googleapis.com/auth/drive.file` for app-created files. Google classifies it as non-sensitive and describes basic app verification. Check the Cloud Console's branding and publishing requirements before wider release. External Testing refresh tokens for this scope expire after seven days. [Sheets scopes](https://developers.google.com/workspace/sheets/api/scopes) · [Token expiry](https://developers.google.com/identity/protocols/oauth2#expiration)
3. **Backend action.** Request offline access, verify single-use state and exchange the code server-side. Confirm the granted scope. Preserve an existing valid refresh token if a later exchange omits one. Use `spreadsheets.create`, store the returned spreadsheet ID for this user and write a test marker into a fixed cell with `valueInputOption=RAW`. Read the same cell back. [Create spreadsheet](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets/create) · [Write values](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/update)

## What O6 and O7 must prove live

Use approved test accounts, registered apps and working callbacks. Record the date, permissions granted, operations that succeeded and any extra click required. Keep tokens, codes and personal information out of reports.

- Complete each consent flow, create the private repository or tracker, verify ownership/access, write and read a harmless marker, then restart NightCrawler and reopen the same resource.
- Retry setup and simulate losing the response after resource creation. Demonstrate that retry recovers the original resource without duplicating it or adopting an unrelated file with the same name.
- Decline permission, revoke access, and reconnect. Show that the user sees a clear next step and that another user's session cannot open the resource.
