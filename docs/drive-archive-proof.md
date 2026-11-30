# Private Drive archive proof

The first live check uses one synthetic job and one generated PDF. Test Google Drive with `drive.file` and an Excel workbook with a private file link. The PDF and workbook can also be delivered together as a ZIP using a relative link. The existing Apify search can supply a result later.

**Local evidence.** The simulated Drive test covers a lost reply after upload, reuse of the same file ID, exact byte readback, rejection of a different account and rejection of a shared PDF. The workbook builder exports a one-row XLSX. The rendered preview and exported link formula were checked. Live Google approval, writes and opening the link in Excel remain pending, as do the in-chat tests.

## Live operator test

1. In a Google Cloud test project that you control, enable **Google Drive API**. Configure Google Auth Platform for an external test audience and add the personal test account. Create a **Desktop app** OAuth client and save its JSON locally outside the repository. This client is for the operator proof, before configuring the host connection. The test only requests `https://www.googleapis.com/auth/drive.file`. [Google desktop authorization](https://developers.google.com/identity/protocols/oauth2/native-app) · [Drive scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
2. From the repository root, use a Python 3.12 environment with `httpx` and `google-auth-oauthlib==1.5.0`. Set `PROOF_DIR` to a new private working directory and `GOOGLE_TEST_CLIENT` to the downloaded test client path. Sign in as the designated test user and review the permission on Google's page. The loopback OAuth flow keeps the token in memory. Keep the provider client JSON, result JSON and proof directory private.

   ```sh
   python backend/proof/make-onboarding-pdfs.py "$PROOF_DIR"
   python backend/proof/drive-archive-proof.py "$GOOGLE_TEST_CLIENT" \
     "$PROOF_DIR/synthetic-resume-v1.pdf" "$PROOF_DIR"
   ```

3. Use the bundled workbook runtime for the proof. Copy `backend/proof/make-drive-proof-workbook.mjs` to a scratch directory with `@oai/artifact-tool` available in `node_modules`, then run:

   ```sh
   node make-drive-proof-workbook.mjs "$PROOF_DIR" "$PROOF_DIR/drive-result.json"
   ```

4. Open `NightCrawler.xlsx` in Excel. Click **Open résumé PDF** with the test account and confirm the exact PDF opens. Open the same link as an unrelated signed-in account in a separate browser profile and confirm access is denied. Do not change the file's sharing settings. Run step 2 again using the same account, PDF and proof directory. Check for the same folder and file ID, exact bytes and one PDF in the folder. The script preallocates and checkpoints IDs before creating either Drive item. [Google Drive ID generation and retries](https://developers.google.com/workspace/drive/api/guides/create-file#generate_ids_to_use_with_your_files)
5. Record redacted evidence. After the Drive proof passes, repeat the flow in a separate personal ChatGPT web account or ChatGPT Work, as applicable, and in Claude. Confirm host support for installation, browser consent, binary delivery and workbook links independently. The intended production connection needs its own user binding, protected token storage and reconnect behavior. Keep the operator's test setup out of end-user onboarding.
