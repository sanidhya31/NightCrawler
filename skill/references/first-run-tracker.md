# First search and Google tracker

The deliverable is a link to one private **Google Sheet** in the Google account that authorized the connection. Google Sheets is the online tracker. Excel and ZIP are separate download options on request, or an explicitly labeled fallback.

## Check Google before starting the paid search

Check the host's built-in Google connection first. Verify ability to create or open a Google spreadsheet, read its rows and write cells. Use per-file access (`drive.file`) where supported. Reuse the same authorization when it covers Drive and Sheets. For Google's hosted MCP route, use the same Google identity and configured app for both. Drive's `create_file` can create the spreadsheet when available in that connector. The Sheets tools read and update it. Use the actual tool schemas.

The operator configures any developer OAuth client. If the host requires that setup or offers only a broader grant, identify the specific blocker. Keep the consent screen available for user review and ask before any scope increase. Do not silently substitute Excel, begin a paid search while this first-run check is blocked, or ask the user to register a developer app or supply a key.

## Create once and save the jobs

Reuse a verified tracker for this user. Otherwise create one named **NightCrawler** in the connected user's private My Drive. Do not grant link or public sharing. Record the returned spreadsheet ID before writing, only in the user's private workspace. If a create response is lost, look for the file using the connector before attempting creation again. If ownership or identity is uncertain, stop and report it. Never write into a spreadsheet inferred only from its display name.

Use **Main**, **Backup**, and **Applied** tabs. Preserve past runs, user edits and any **Past**, **Backlog**, or **Trial search** tabs. Reuse existing tabs after checking their headers. Add native **Applied** and **Spotlight** checkboxes to Main. The older `Apply?` column can stay if already present. The Applied checkbox records an application the user already submitted.

## Split the results before drafting

Ask for approval for one run targeting 50 postings by default. Allow up to 100 if the user requests a larger search and approves the cost. For the LinkedIn Actor, set `limitPerSource` when supported. With multiple URLs, divide the intended total across sources and use a provider-wide limit when available. Skip company enrichment unless needed. Retrieve the whole approved dataset, including later pages. Report shortages. If the provider returns fewer than requested, keep the same filters and budget until the user asks for another run.

In one pass, score fit using short posting details and the user's confirmed preferences. Apply strict filters separately from the fit score. Before writing any application drafts, save `ranked.json` with an ISO `found_on` date and `jobs`. Each job has `title`, `companyName`, HTTPS `link`, Boolean `matches_filters`, integer `fit` from 0 to 100, optional `location`, verified ISO `postedAt` or blank, and optional short `role_tags` shared across similar roles. `order` defaults to `newest`. Use `fit` for fit-first or `provided` when the user requested another order and the list already follows it. Keep résumé text and tool credentials out of these files.

```sh
python scripts/search_plan.py ranked.json > search-plan.json
python scripts/search_plan.py search-plan.json --tracker > tracker-rows.json
```

The saved plan deduplicates results and selects up to ten eligible jobs by fit, breaking ties by posting date. The display order still defaults to newest first. Other unique jobs go into Backup, and jobs outside the filters are marked there. For later runs, include `seen_links` from the tracker snapshot when generating `ranked.json`. Publish the plan through tracker sync below and read back all affected rows. After an uncertain write, reread before retrying. Use the same plan for writing and tailoring. If execution is unavailable, state that automatic drafting eligibility cannot be verified and stop before drafting.

## Repeat runs and Main checkboxes

At the start of a rerun or on a tracker refresh, open the same saved spreadsheet. Create only missing tabs. Read the used grids on Main, Backup and Applied starting at A1, so the helper can find each header and leave any banner rows intact. Use the actual CellData action (for example `get_spreadsheet_cells`). Prepare local JSON with `spreadsheet_id`, ISO `applied_on`, `sheet_specs` keyed by tab name with `sheetId` and `gridProperties`, and `tabs` keyed by tab name with rows of scalar or Sheets CellData values. Keep `userEnteredValue`, `userEnteredFormat`, `textFormatRuns`, `note`, `dataValidation`, and `hyperlink` so metadata survives the move. Empty tabs may use an empty row list.

```sh
python scripts/tracker_sync.py tracker-snapshot.json
```

First call it without `plan` to handle checkboxes. Address any returned `spotlight` selection, then pass the returned `spotlight_done` on a fresh snapshot once the export succeeds. Pass `write` to the Sheets connector for a single `batchUpdate`. Before submitting it, recheck that the three snapshots are still current. If the reply is uncertain, read back before retrying. Preserve the spreadsheet ID. The Applied rows keep their posting, notes, résumé and cover-letter links. The original Apply? column is separate from Applied.

After a successful search, add that run's saved `plan` to the fresh snapshot and run tracker sync again. Previous unchecked Main rows go at the top of Backup, followed by new Backup rows and older Backup rows. The new shortlist goes into Main. Jobs already present in the tracker stay excluded from fresh tailoring. Preserve the current Main if the search fails. Do not replay a superseded run plan. Confirm the new Main rows and retained document links on readback.

### Export Spotlight

Process the selection in a desktop-capable NightCrawler session. Use the exact files linked on the checked Main rows. Locate locally retained copies or download the exact private Drive versions with the user's existing connection. Include linked or manifest-verified `.tex` sources when available. Verify the files and match the original manifest hashes where available. Save a private JSON list with each job's `link`, `company`, `role`, and `files` mapping from a readable document label to its absolute local `path` and `sha256`.

```sh
python scripts/spotlight_export.py selected-files.json
```

The export uses `Desktop/Spotlight/NightCrawler` and a subfolder per selected job. It replaces its own previous export and preserves other files in Spotlight. If there are no selected jobs, keep the current export. After success, clear the exported Spotlight selections through tracker sync. If the host cannot use the Desktop or retrieve a verified file, keep the selections intact, explain which files are pending, and give the user the simplest way to continue. Google Sheets checkboxes are processed when NightCrawler runs or when the user asks for a refresh. A click in the browser alone does not write to the user's computer.

## Add document links to the matching row

After saving verified PDFs, read the current header row and find the unique row matching the saved posting URL in the verified tracker. Use the appropriate résumé and cover-letter columns for the document languages. If a second cover-letter language needs a new column, add a labeled column without shifting or replacing existing tracker data. Use the exact private Drive URLs from the saved file records. Write only the intended document cells. Preserve the user's notes, status and other cells.

For Backup, use `resume_from` in the saved plan to look up an already verified Main résumé of the appropriate language. Reuse the exact same PDF link, label it as a reused résumé for review, and leave the cover letter blank. Clear `resume_from` if there is no suitable résumé or the suggested copy is too specific to another employer. Use the same reviewed plan for the downloaded Excel workbook. Never generate or reupload documents for Backup.

Read the updated cells back and compare the links to the saved URLs. If interrupted, reread the same row and repair only the missing links. If a cell contains a different link, replace it only when the user requested a revision and it still points to the version being revised. Otherwise report the conflict. Keep the PDFs, folder IDs and search run available so a retry needs neither a new upload nor a new search.

References: [Drive file creation](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/create_file), [Sheets updates](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/update_spreadsheet), [Sheets reads](https://developers.google.com/workspace/sheets/api/reference/mcp/tools_list/get_spreadsheet).
