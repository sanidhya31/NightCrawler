# First search and Google tracker

The deliverable is a link to one private **Google Sheet** in the Google account that authorized the connection. Google Sheets is the online tracker. Excel and ZIP are separate download options on request, or an explicitly labeled fallback.

## Check Google before starting the paid search

Check the host's built-in Google connection first. Verify ability to create or open a Google spreadsheet, read its rows and write cells. Use per-file access (`drive.file`) where supported. Reuse the same authorization when it covers Drive and Sheets. For Google's hosted MCP route, use the same Google identity and configured app for both. Drive's `create_file` can create the spreadsheet when available in that connector. The Sheets tools read and update it. Use the actual tool schemas.

The operator configures any developer OAuth client. If the host requires that setup or offers only a broader grant, identify the specific blocker. Keep the consent screen available for user review and ask before any scope increase. Do not silently substitute Excel, begin a paid search while this first-run check is blocked, or ask the user to register a developer app or supply a key.

## Create once and save the jobs

Reuse a verified tracker for this user. Otherwise create one named **NightCrawler** in the connected user's private My Drive. Do not grant link or public sharing. Record the returned spreadsheet ID before writing, only in the user's private workspace. If a create response is lost, look for the file using the connector before attempting creation again. If ownership or identity is uncertain, stop and report it. Never write into a spreadsheet inferred only from its display name.

Use **Main** and **Backup** tabs. Preserve past runs and user edits. Keep any existing **Past**, **Backlog**, **Applied**, or **Trial search** tabs. Reuse an existing Main or Backup tab after checking its headers. Leave document links and Apply? blank until there is actual data. Nothing in the sheet authorizes an application.

## Split the results before drafting

Ask for approval for one run targeting 50 postings by default. Allow up to 100 if the user requests a larger search and approves the cost. For the LinkedIn Actor, set `limitPerSource` when supported. With multiple URLs, divide the intended total across sources and use a provider-wide limit when available. Skip company enrichment unless needed. Retrieve the whole approved dataset, including later pages. Report shortages. If the provider returns fewer than requested, keep the same filters and budget until the user asks for another run.

In one pass, score fit using short posting details and the user's confirmed preferences. Apply strict filters separately from the fit score. Before writing any application drafts, save `ranked.json` with an ISO `found_on` date and `jobs`. Each job has `title`, `companyName`, HTTPS `link`, Boolean `matches_filters`, integer `fit` from 0 to 100, optional `location`, verified ISO `postedAt` or blank, and optional short `role_tags` shared across similar roles. `order` defaults to `newest`. Use `fit` for fit-first or `provided` when the user requested another order and the list already follows it. Keep résumé text and tool credentials out of these files.

```sh
python scripts/search_plan.py ranked.json > search-plan.json
python scripts/search_plan.py search-plan.json --tracker > tracker-rows.json
```

The saved plan deduplicates results and selects up to ten eligible jobs by fit, breaking ties by posting date. The display order still defaults to newest first. Other unique jobs go into Backup, and jobs outside the filters are marked there. Write the prepared rows as literal values in the actual columns on the verified tabs. Match existing rows by posting URL, preserve user notes and history, append only missing rows, and read back both sets before reporting the counts and link. After an interrupted write, reread before retrying. Keep the same plan for writing and tailoring. If execution is unavailable, state that the automated shortlist and document limit could not be verified and stop before drafting.

## Add document links to the matching row

After saving verified PDFs, read the current header row and find the unique row matching the saved posting URL in the verified tracker. Use the appropriate résumé and cover-letter columns for the document languages. If a second cover-letter language needs a new column, add a labeled column without shifting or replacing existing tracker data. Use the exact private Drive URLs from the saved file records. Write only the intended document cells. Preserve the user's notes, status and other cells.

For Backup, use `resume_from` in the saved plan to look up an already verified Main résumé of the appropriate language. Reuse the exact same PDF link, label it as a reused résumé for review, and leave the cover letter blank. Clear `resume_from` if there is no suitable résumé or the suggested copy is too specific to another employer. Use the same reviewed plan for the downloaded Excel workbook. Never generate or reupload documents for Backup.

Read the updated cells back and compare the links to the saved URLs. If interrupted, reread the same row and repair only the missing links. If a cell contains a different link, replace it only when the user requested a revision and it still points to the version being revised. Otherwise report the conflict. Keep the PDFs, folder IDs and search run available so a retry needs neither a new upload nor a new search.

References: [Drive file creation](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/create_file), [Sheets updates](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/update_spreadsheet), [Sheets reads](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/get_spreadsheet).
