# First search and Google tracker

The deliverable is a link to one private **Google Sheet** in the Google account that authorized the connection. Google Sheets is the online tracker. Excel and ZIP are separate download options on request, or an explicitly labeled fallback.

## Check Google before starting the paid search

Check the host's built-in Google connection first. Verify ability to create or open a Google spreadsheet, read its rows and write cells. Use per-file access (`drive.file`) where supported. Reuse the same authorization when it covers Drive and Sheets. For Google's hosted MCP route, use the same Google identity and configured app for both. Drive's `create_file` can create the spreadsheet when available in that connector. The Sheets tools read and update it. Use the actual tool schemas.

The operator configures any developer OAuth client. If the host requires that setup or offers only a broader grant, identify the specific blocker. Keep the consent screen available for user review and ask before any scope increase. Do not silently substitute Excel, begin a paid search while this first-run check is blocked, or ask the user to register a developer app or supply a key.

## Create once and write the trial

Reuse a verified tracker for this user. Otherwise create one named **NightCrawler** in the connected user's private My Drive. Do not grant link or public sharing. Record the returned spreadsheet ID before writing, only in the user's private workspace. If a create response is lost, look for the file using the connector before attempting creation again. If ownership or identity is uncertain, stop and report it. Never write into a spreadsheet inferred only from its display name.

Use a **Trial search** tab, with **Past**, **Backlog** and **Applied** as the initial additional tabs when the host can create them. Leave those tabs empty on the trial. Preserve existing tabs and rows. The trial uses the old tracker headings plus Location. Put the verified job URLs in Job link and leave Résumé, Cover letter, Match score and Apply? empty until there is actual data. Nothing in the sheet authorizes an application.

After one approved Apify run, read the results from that run and apply the skill's search filters and sort order before taking up to three distinct matching job rows. Write those rows in that order and remember the run ID for retries. If there are fewer results, publish the actual count. For zero results, show the filters and ask whether to adjust them without starting another run.

Read A1:L4 in the verified Trial search tab. Prepare literal Google Sheets cell values using `scripts/trial_tracker.py` from the checkout root or unpacked skill folder. Its JSON input includes `spreadsheet_id`, numeric `sheet_id`, ISO date `found_on`, `jobs` (maximum three with `title`, `companyName`, `link` and optional `location`) and `existing_rows` from that read. Do not insert credentials, résumé content or raw tool responses. Send the returned `write` arguments to the Sheets connector's `update_spreadsheet` when present. The payload writes string cells, including any title starting with a formula character. Serially read then write for one trial. If the block already holds other values, preserve them and report the conflict. After a timeout, reread the range before deciding whether to resend. On hosts without Python, follow the same write and readback rules with native tool calls.

Read back A1:L4 and verify the actual results and URLs before reporting success. Return the sheet's verified URL and the actual job count. The user can open the same sheet later. If creation, writing or readback fails, explain the step that failed and preserve the search results for a save retry.

## Add document links to the matching row

After saving verified PDFs, read the current header row and find the unique row matching the saved posting URL in the verified tracker. Use the appropriate résumé and cover-letter columns for the document languages. If a second cover-letter language needs a new column, add a labeled column without shifting or replacing existing tracker data. Use the exact private Drive URLs from the saved file records. Write only the intended document cells. Preserve the user's notes, status and other cells.

Read the updated cells back and compare the links to the saved URLs. If interrupted, reread the same row and repair only the missing links. If a cell contains a different link, replace it only when the user requested a revision and it still points to the version being revised. Otherwise report the conflict. Keep the PDFs, folder IDs and search run available so a retry needs neither a new upload nor a new search.

References: [Drive file creation](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/create_file), [Sheets updates](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/update_spreadsheet), [Sheets reads](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/get_spreadsheet).
