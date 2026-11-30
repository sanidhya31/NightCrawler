# Private Drive archive proof

The first live check uses the existing CBRE job from Apify and one synthetic PDF. Test Google Drive with `drive.file` and an Excel workbook with a private file link. The workbook builder also supports a relative PDF link for packaging both files in a ZIP.

**30 November 2026.** Installed `google-auth-oauthlib==1.5.0` and `httpx==0.29.0` from PyPI in a temporary Python 3.12 environment. Dependency and import checks passed. All 52 local tests passed. The simulated Drive proof covers a lost upload reply, exact PDF readback, ownership and privacy checks, and reuse of the folder and file IDs. It rejects a second app-visible file in the folder. The connected Apify tool reread one existing CBRE job without an Actor run. A local XLSX with that row and a simulated Drive URL passed visual and saved-file checks. Excel link access remains unverified.

**Live operator evidence · 30 November 2026.** The dedicated Cloud project has the Drive API enabled and no linked billing account. The OAuth app is in External Testing with one test user and only `drive.file` configured. The operator registered a desktop client, completed the loopback consent, and authorized only `drive.file`. The Drive API verified a private folder and one private PDF, both owned by the test account. Readback matched the synthetic source bytes. The retry reused the folder and file IDs and found one app-visible file in the folder. The source and readback SHA-256 was `3599a286731fc3e1f70dd9112d26dfddc68d1b345068954b5942fd5198e26698`.

The exported workbook contains the existing CBRE row and the private Drive preview link for that file ID. The owner opened the exact saved workbook URL in the browser and Drive rendered the PDF. The same file preview returned “You need access” under a separately signed-in Google account. The denial page showed that account as the active user. An unauthenticated request to the corresponding download URL redirected to Google sign-in and returned no PDF. Clicking from inside Excel is pending. Excel for the web showed a Microsoft sign-in prompt.

**Personal ChatGPT web.** The signed-in web account showed the installed NightCrawler Apify plugin. The built-in Google Drive plugin lists folder creation, file upload and raw-file fetch. After approval to start installation, Gmail, Calendar and Contacts were turned off. The Google OAuth request still included full Drive, Drive read-only and additional document scopes. The OAuth tab was closed before granting access.

The same web account offered custom MCP setup and discovered Google's authorization endpoints for `https://drivemcp.googleapis.com/mcp/v1`. Its form required a user-defined OAuth client and displayed the ChatGPT callback. The Drive MCP API is enabled in the unbilled proof project. The operator web client form is prepared with the exact callback and the AI-powered agent setting. ChatGPT's default scope selection has only `drive.file` checked, with no base scopes and OIDC off. Web client creation, actual Google consent, installation, binary delivery and retry are pending. [Google Drive MCP setup](https://developers.google.com/workspace/drive/api/guides/configure-mcp-server)

## Live operator test

1. In a Google Cloud test project that you control, enable **Google Drive API**. Configure Google Auth Platform for an external test audience and add the personal test account. Create a **Desktop app** OAuth client and save its JSON locally outside the repository. This client is for the operator proof, before configuring the host connection. The test only requests `https://www.googleapis.com/auth/drive.file`. [Google desktop authorization](https://developers.google.com/identity/protocols/oauth2/native-app) · [Drive scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
2. From the repository root, use a Python 3.12 environment with `httpx==0.29.0` and `google-auth-oauthlib==1.5.0`. Set `PROOF_DIR` to a new private working directory and `GOOGLE_TEST_CLIENT` to the downloaded test client path. Sign in as the designated test user and review the permission on Google's page. The loopback OAuth flow keeps the access token in memory. Keep the provider client JSON, result JSON and proof directory private.

   ```sh
   python backend/proof/make-onboarding-pdfs.py "$PROOF_DIR"
   python backend/proof/drive-archive-proof.py "$GOOGLE_TEST_CLIENT" \
     "$PROOF_DIR/synthetic-resume-v1.pdf" "$PROOF_DIR"
   ```

3. Use the bundled workbook runtime for the proof. Save the existing Apify row's `title`, `companyName` and `link` in a local `apify-job.json`. Copy `backend/proof/make-drive-proof-workbook.mjs` to a scratch directory with `@oai/artifact-tool` available in `node_modules`, then run:

   ```sh
   node make-drive-proof-workbook.mjs "$PROOF_DIR" "$PROOF_DIR/drive-result.json" \
     "$PROOF_DIR/apify-job.json"
   ```

4. Open `NightCrawler.xlsx` in Excel. Click **Open résumé PDF** with the owner signed in, then use Drive's Download control if it opens in the browser. Verify that the download matches the source bytes. Open the same link as an unrelated signed-in account and confirm access is denied. Keep the file private. The script automatically repeats the save and byte verification, compares folder and file IDs, and checks for exactly one app-visible file. To test reconnect and resume, run step 2 again with the same account, PDF and proof directory. [Google Drive ID generation and retries](https://developers.google.com/workspace/drive/api/guides/create-file#generate_ids_to_use_with_your_files)
5. After the operator proof, repeat the same flow in the actual personal ChatGPT web account. Confirm browser sign-in, a per-file grant, private folder creation, binary delivery, exact readback, an Excel download and a retry. Google's hosted Drive MCP documents binary upload and readback tools that list `drive.file` among their accepted scopes. ChatGPT installation, OAuth and binary delivery through that route remain unverified. Any OAuth registration belongs to the operator. [Google Drive MCP setup](https://developers.google.com/workspace/drive/api/guides/configure-mcp-server) · [Upload tool](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/create_file) · [Download tool](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/download_file_content)
