# First run with NightCrawler

Open the NightCrawler checkout as the project in your assistant. Start a session in that project. The pilot branch includes a project skill for both Codex and Claude Code.

| Assistant | Start real setup |
|---|---|
| Codex | Select NightCrawler from the skill picker or use `$nightcrawler` |
| Claude Code | Type `/nightcrawler` |

If the assistant just cloned the repo into a subfolder, tell it to read the NightCrawler skill and start setup in the current chat, or open the clone as the project to use the shortcut. You can also say:

> Start my real NightCrawler setup. Connect Apify first, then Google Drive and Sheets. Ask for my résumé and save it privately, then ask for my job filters. Run one approved trial of up to three jobs and give me the private Google Sheets link.

1. Sign in to Apify and approve access if you haven't connected it.
2. Choose your Google account and approve file access. NightCrawler checks it can create and write your private tracker.
3. Upload your base résumé. Confirm the extracted facts. NightCrawler keeps a copy in your private workspace, outside the repository.
4. Tell it your filters, for example “Accounting jobs in Frankfurt posted this week, including hybrid.” Approve the trial search limit.
5. Open the **Google Sheets** link for the trial results. The **Trial search** tab holds up to three real matches. **Past**, **Backlog** and **Applied** are available when the connector supports creating tabs.

| What you want | Extra sign-in |
|---|---|
| Make documents for jobs you supply or explicitly request a sample | None |
| Complete guided setup and receive a live trial in Google Sheets | Approve Apify and Google if you haven't connected them |
| Run later searches into your existing tracker | Reuse both connections while they're valid |

For a downloadable copy, ask for Excel or a ZIP. Keep the workbook and PDFs together when extracting a ZIP. The portable pilot works without a GitHub connection or the personal VPS.

The project shortcut is for the listed coding assistants. If the host lacks a Google connection with spreadsheet creation, read and write, the setup stops there and tells you what is missing. Developer OAuth setup belongs to the operator. [Live verification status](LAUNCH-STATUS.md).

For assistants and developers, see the [delivery commands and test limits](DELIVERY.md). The [launch status](LAUNCH-STATUS.md) records which parts have passed a live host test.
