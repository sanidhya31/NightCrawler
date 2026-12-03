# Portable delivery increment

NightCrawler now includes a portable skill and a local delivery command for a host with Python file execution. The LLM supplies the confirmed résumé and tailored drafts. Code builds PDFs, an Excel tracker with native links, and a ZIP with every document. This path runs without the personal VPS.

The [first-use flow](FIRST-USE.md) connects Apify and Google, saves the base résumé privately, then searches for 50 postings by default. The [search plan](../skill/references/first-run-tracker.md#split-the-results-before-drafting) creates Main and Backup for Google Sheets and limits drafting to Main. Use the saved plan with `--search-plan` to include Main and Backup in Excel. The batch supports English and German under `variants` and can label drafts with `--draft`. A demo or supplied postings can use the document command without provider accounts.

## Developer check

```sh
python -m pip install -r scripts/delivery-requirements.txt
python scripts/deliver.py skill/references/batch.example.json /tmp/nightcrawler-output
python scripts/package_skill.py /tmp/nightcrawler-skill.zip
```

The batch example has two synthetic jobs and two candidate-document pairs. Supply the actual user's confirmed JSON using that shape. Each application needs a stable ID. A changed draft creates a new content-addressed batch. An identical retry checks the existing files and returns the same output. A failed build stays in temporary storage until complete. Concurrent attempts publish one complete batch. Preserve the output directory and its ZIP between returns to a resumable execution session.

Users extract the whole delivery ZIP and open the workbook. Local links open the corresponding PDFs. The manifest contains the file hashes and a small set of job fields. Job fields are stored as literal Excel text. The distributed skill has instructions, a synthetic example and runtime scripts.

## Private storage

The operator Drive API proof passed private upload, owner access, second-account denial and retry. The full personal ChatGPT web connection is still pending. The [portable skill](../skill/SKILL.md#save-finished-documents-to-private-drive) groups tailored PDFs under `NightCrawler/YYYY-MM-DD/company-job-title/` and keeps optional reusable résumés in `NightCrawler/library/`. Each application keeps its first folder and each changed PDF gets a new file. During a save, the skill uses authorized Drive tools, verifies private ownership and downloaded file hashes, and retains folder and file IDs for retry. The nested layout still needs a live host test. The delivery command itself makes no provider calls.

After a verified upload, add only Google's file preview links under `drive_links[application_id].resume` and `.cover_letter` in the batch. Rerun delivery to rebuild the workbook with those private links. PDFs remain included in the ZIP. A browser may request sign-in to the file owner's Google account. Test clicking from Excel separately. Connection/token management belongs to the host's protected connection store.

## Validation and release limits

Ten local delivery tests cover source facts and IDs, two jobs at one employer, version retention, identical and simultaneous retries, corrupted prior output, text-only job fields, private link validation and the package file list. The legacy backend's 52 tests also pass. An independent reviewer ran the packaged skill and concurrent first builds. PDF pages and a rendered workbook were visually inspected. A reader verified all six native hyperlinks and all four bundled PDF destinations.

The skill's LaTeX layout adapts Christian Maria Giannetti's [Elegant resume template](https://www.overleaf.com/latex/templates/elegant-resume-template/gcnbfnxkcwby) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It keeps the navy heading style, uses standalone A4 source and simplifies contact and skills blocks for linear text reading. `python scripts/deliver.py batch.json output --latex` writes the editable sources and compiles those exact files with Tectonic. Tectonic can fetch packages while compiling a synthetic setup file. The application files compile offline. The ZIP contains the paired `.tex` and PDF files. Google Sheets and Excel link to the PDFs. Hosts need a compatible compiler and cache, and each employer's parser may behave differently.

The existing command without `--latex` still uses ReportLab's embedded Vera fonts and English headings. Both paths use the same structure and source-ID checks. The LLM and user still review the truth of summaries, rewritten bullets and cover-letter claims.

Host storage may expire. Recover the profile or previous delivery from an authorized durable workspace before promising cross-chat continuity. A generic skill ZIP requires a host that supports loading instructions and executing its scripts. The package alone does not install Apify or Google authorization. Personal ChatGPT web installation, Drive file transfer, Excel hyperlink clicking and the full no-help user journey remain release checks.
