# First run with NightCrawler

Open the NightCrawler checkout as the project in your assistant. Start a session in that project. The pilot branch includes a project skill for both Codex and Claude Code.

| Assistant | Start real setup |
|---|---|
| Codex | Select NightCrawler from the skill picker or use `$nightcrawler` |
| Claude Code | Type `/nightcrawler` |

If the assistant just cloned the repo into a subfolder, tell it to read the NightCrawler skill and start setup in the current chat, or open the clone as the project to use the shortcut. You can also say:

> Set up NightCrawler for my real job search. Check my Apify connection first. If I need to connect it, guide me to browser sign-in. Ask me what job and location I want. Search when the connection and spending approval are ready.

NightCrawler uses the current host's authorized Apify connection. If you haven't connected it, approve the official Apify connection on its site. Then ask for jobs in plain language. For example, “Find accounting jobs in Frankfurt posted this week.” You can search before sharing a résumé. Upload it when you want a tailored application, then confirm the facts and drafts. If you already have job postings, give the assistant those and skip Apify.

| What you want | Extra sign-in |
|---|---|
| Make documents for jobs you supply or explicitly request a sample | None |
| Run a fresh search through a supported connection | Sign in to Apify and approve access |
| Save your files privately to Drive through a supported connection | Sign in to Google and approve file access |

Extract the full result ZIP and open `NightCrawler.xlsx`. Keep the workbook and PDFs together so the document links can find the files. The portable pilot works without a GitHub connection or the personal VPS.

The project shortcut is for the listed coding assistants. The personal ChatGPT web setup is tracked separately in [launch status](LAUNCH-STATUS.md).

For assistants and developers, see the [delivery commands and test limits](DELIVERY.md). The [launch status](LAUNCH-STATUS.md) records which parts have passed a live host test.
