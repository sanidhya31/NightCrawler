# First run with NightCrawler

Open the NightCrawler checkout as the project in your assistant and start a chat there. Use the command below once to start setup. Opening the folder alone leaves the assistant waiting for your first message.

| Assistant | Start real setup |
|---|---|
| Codex | Select NightCrawler from the skill picker or use `$nightcrawler` |
| Claude Code | Type `/nightcrawler` |

If the assistant just cloned the repo into a subfolder, tell it to read the NightCrawler skill and start setup in the current chat, or open the clone as the project to use the shortcut. You can also say:

> Start my real NightCrawler setup in this chat. Guide me through account approval, résumé and filters, then run one approved trial and help me review drafts for the best match. Return my private Google Sheet.

1. Sign in to Apify and approve access if you haven't connected it.
2. Choose your Google account and approve file access if needed. NightCrawler checks whether the existing connection can handle both Drive and Sheets.
3. Upload your base résumé. Confirm the extracted facts. NightCrawler keeps a copy in your private workspace, outside the repository.
4. Tell it the role and location you want. NightCrawler searches LinkedIn and shows the newest matches first. You can say “only jobs posted this week,” ask for another job board, or change the order. Approve the trial search limit.
5. Open the **Google Sheets** link for the trial results. The **Trial search** tab holds up to three real matches. **Past**, **Backlog** and **Applied** are available when the connector supports creating tabs.
6. Review the résumé and cover-letter drafts for the best match. When you approve private Drive storage, NightCrawler saves the reviewed PDFs and checks the links in the same tracker row.

| What you want | Extra sign-in |
|---|---|
| Make documents for jobs you supply or explicitly request a sample | None |
| Complete guided setup and receive a live trial in Google Sheets | Approve Apify and Google if you haven't connected them |
| Run later searches into your existing tracker | Reuse both connections while they're valid |

For a downloadable copy, ask for Excel or a ZIP. Keep the workbook and PDFs together when extracting a ZIP. The portable pilot works without a GitHub connection or the personal VPS.

## Try setup again

If you opened this repository as a Codex project, update to the latest `main` or open a fresh copy. Start a new chat in that project and run `$nightcrawler`. The skill comes from the repository. If you previously installed a separate copy, replace that copy with the latest package. You can keep your résumé, tracker and Drive files. Existing account connections can still be reused in a new chat.

The project shortcut is for the listed coding assistants. If the host lacks a Google connection with spreadsheet creation, read and write, the setup stops there and tells you what is missing. Developer OAuth setup belongs to the operator. [Live verification status](LAUNCH-STATUS.md).

For assistants and developers, see the [delivery commands and test limits](DELIVERY.md). The [launch status](LAUNCH-STATUS.md) records which parts have passed a live host test.
