# First run with NightCrawler

Open the NightCrawler skill ZIP in an assistant that can read the package, run Python and return files. If your assistant is already working from this checkout, it can package the skill for you. Paste this:

> Set up NightCrawler here and run the bundled sample first. Handle the technical setup in your workspace. Give me the ZIP with its PDFs and Excel tracker. After that, help me prepare applications from my résumé and jobs I provide. Ask me to connect a provider only if I request live search or private Drive storage.

Extract the full result ZIP and open `NightCrawler.xlsx`. Keep the workbook and PDFs together so the row links can find the documents. When you use your own résumé, review the extracted facts and drafts before the assistant produces the final files.

| What you want | Extra sign-in |
|---|---|
| Try the sample or make documents for jobs you supply | None |
| Run a fresh search through a supported connection | Sign in to Apify and approve access |
| Save your files privately to Drive through a supported connection | Sign in to Google and approve file access |

If a host cannot run the package or connect a provider, have it identify the exact limitation. You can still use the sample ZIP to see the output, or use an assistant that supports file execution for jobs you supply. The portable pilot does not require the personal VPS or a GitHub connection.

For assistants and developers, see the [delivery commands and test limits](DELIVERY.md). The [launch status](LAUNCH-STATUS.md) records which parts have passed a live host test.
