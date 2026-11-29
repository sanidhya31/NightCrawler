"""Public publisher information for the NightCrawler archive connection."""

from html import escape

from starlette.responses import HTMLResponse

PAGES = {
    "/": ("NightCrawler Archive", """
        <p>Save résumés and cover letters from ChatGPT in a private repository under your personal
        GitHub account. Open the exact file you saved using its commit link.</p>
        <h2>Connect your archive</h2>
        <ol><li>Open NightCrawler Archive in the ChatGPT plugin directory.</li>
        <li>Connect, choose your GitHub account, and review GitHub’s repository permission.</li>
        <li>Ask NightCrawler to set up your private archive. It creates
        <code>nightcrawler-archive</code> in your personal GitHub account.</li></ol>
    """),
    "/support": ("Support", """
        <h2>Reconnect</h2>
        <p>Reconnect the plugin in ChatGPT if the connection expires. To revoke the GitHub grant,
        go to <a href="https://github.com/settings/applications">GitHub → Settings → Applications</a>,
        open Authorized OAuth Apps, and revoke NightCrawler Archive. Your archive stays
        in GitHub.</p>
        <h2>Repository name conflict</h2>
        <p>If another repository uses <code>nightcrawler-archive</code>, setup stops. You can rename
        the unrelated repository in GitHub if you want to free the name. If you renamed an existing
        NightCrawler archive, restore its original name.</p>
        <h2>Contact</h2>
        <p>For help or privacy requests, contact {contact}. Include the step and any error text.
        Keep credentials and application documents out of support messages.</p>
    """),
    "/privacy": ("Privacy policy", """
        <p>{publisher} operates NightCrawler Archive.</p>
        <h2>GitHub access</h2>
        <p>GitHub’s OAuth app permission <code>repo</code> grants broad access to repositories you can
        access, including private repositories. NightCrawler uses it to verify your GitHub identity
        and create, save to, or read from your private NightCrawler archive. NightCrawler passes
        ChatGPT a separate authorization credential for this service.</p>
        <h2>Information and recipients</h2>
        <p>NightCrawler processes your GitHub account ID and login, the archive repository ID and
        URL, file paths, commit identifiers, and the contents you ask it to save or retrieve. Render
        hosts the service. GitHub receives archive operations and stores the file history. ChatGPT
        receives the tool results and the contents you ask to retrieve. GitHub and OpenAI handle
        their respective copies under their own policies.</p>
        <h2>Storage and retention</h2>
        <p>The service processes file contents in memory while responding. Archive files and commit
        history remain in your GitHub account until you remove them. The matching GitHub account and
        repository IDs and a creation marker stay on the service until you request removal or the
        service closes. This prevents an unrelated repository from being used as your archive.</p>
        <p>The service stores encrypted OAuth grants for up to 30 days, client registrations for
        up to 180 days, and temporary authorization transactions for up to 15 minutes.
        Expired records are cleared hourly while the service is running. Managed disk snapshots may retain older encrypted
        copies for up to seven days. The service does not enable HTTP access logging.</p>
        <h2>Controls</h2>
        <p>You can disconnect in ChatGPT and revoke the OAuth grant in GitHub. You can manage the
        archive and its history in GitHub. Contact {contact} for access or deletion requests.
        Removing the archive association can prevent NightCrawler from reopening that existing
        repository. The repository remains under your control.</p>
    """),
    "/terms": ("Terms of service", """
        <p>{publisher} provides NightCrawler Archive for storing and retrieving your
        job-application documents. Use a personal GitHub account you control and archive material
        you have the right to store. Keep passwords, API keys, government identifiers, and financial
        or medical records out of the archive.</p>
        <p>Saving a changed file at the same path updates the current file and keeps its previous
        commit in the repository. You control the repository and are responsible for its visibility,
        access settings, and retention. You can disconnect at any time. Availability depends on
        ChatGPT, GitHub, and the hosting service.</p>
        <p>For help with the archive or these terms, contact {contact}.</p>
    """),
}


def public_page(path, publisher, support_email):
    title, copy = PAGES[path]
    contact = "the publisher"
    if support_email:
        email = escape(support_email, quote=True)
        contact = f'<a href="mailto:{email}">{email}</a>'
    copy = copy.format(publisher=escape(publisher), contact=contact)
    return HTMLResponse(f"""<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | NightCrawler</title>
<style>
    body {{font: 1rem/1.65 system-ui, sans-serif; color: #172239; background: #f6f8fc;
          max-width: 44rem; margin: 0 auto; padding: 1.5rem;}}
    nav {{display: flex; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid #b8c7dc;
         padding-bottom: 1rem;}}
    h1 {{font-size: clamp(2rem, 6vw, 3rem); line-height: 1.1; margin-top: 2.2rem;}}
    h2 {{font-size: 1.22rem; margin-top: 1.7rem;}}
    a {{color: #244e89;}}
    code {{overflow-wrap: anywhere;}}
</style>
<nav aria-label="NightCrawler"><a href="/">Archive</a><a href="/support">Support</a>
<a href="/privacy">Privacy</a><a href="/terms">Terms</a></nav>
<main><h1>{title}</h1>{copy}</main>
</html>""", headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
        "Referrer-Policy": "no-referrer",
        "X-Content-Type-Options": "nosniff",
    })
