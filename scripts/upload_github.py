"""
upload_github.py  -  publish a date's job PDFs to a PRIVATE GitHub repo and write
                     clickable github.com blob links into the sheet.

Replaces upload_public.py (GCS) with a free, no-billing, private host. The blob
viewer URLs render PDFs inline for anyone logged into GitHub with access to the
private repo (i.e. you). Not public, not search-indexed.

Host repo settings come from config.json -> "github":
  {"owner": ..., "repo": ..., "branch": "main", "local_clone": "/path/to/clone"}
The repo must be an existing (private) GitHub repo cloned locally at local_clone.

Usage:
  python upload_github.py <YYYY-MM-DD>
"""

import sys
import json
import shutil
import subprocess
import gspread
from pathlib import Path
from google.oauth2.service_account import Credentials

ROOT     = Path(__file__).resolve().parent.parent
CONFIG   = ROOT / "config.json"
MANIFEST = ROOT / "library" / "manifest.json"

# Host repo settings come from config.json -> "github" (personal, gitignored):
#   {"owner": ..., "repo": ..., "branch": "main", "local_clone": "/path/to/clone"}
_GH      = json.loads(CONFIG.read_text(encoding="utf-8")).get("github", {})
OWNER    = _GH.get("owner", "")
REPO     = _GH.get("repo", "")
BRANCH   = _GH.get("branch", "main")
HOST_DIR = Path(_GH.get("local_clone", ""))
if not (OWNER and REPO and HOST_DIR.name):
    sys.exit("config.json 'github' section is incomplete: need owner, repo, local_clone.")


def slugs_in_order(run_dir):
    jobs = []
    for d in sorted(run_dir.iterdir()) if run_dir.exists() else []:
        jr = d / "job-row.json"
        if d.is_dir() and jr.exists():
            try:
                link = json.loads(jr.read_text(encoding="utf-8")).get("job_link", "").strip()
            except Exception:
                link = ""
            jobs.append((d.name, link))
    rank = {}
    ranked = run_dir / "ranked.json"
    if ranked.exists():
        for i, x in enumerate(json.loads(ranked.read_text(encoding="utf-8"))):
            rank[str(x.get("link", "")).strip()] = i
    jobs.sort(key=lambda t: rank.get(t[1], 10**6))
    return [slug for slug, _ in jobs]


def stage(local_path, blob_name):
    """Copy a PDF into the host repo at blob_name; return its github blob URL."""
    dest = HOST_DIR / blob_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(local_path, dest)
    # /raw/ serves the file with content-type application/pdf so the browser's PDF
    # viewer opens it directly (uses the logged-in session for the private repo).
    # /blob/ is avoided: GitHub's inline PDF preview is unreliable ("unable to render").
    return f"https://github.com/{OWNER}/{REPO}/raw/{BRANCH}/{blob_name}"


def hl(url, label):
    return f'=HYPERLINK("{url}","{label}")'


def git_push(date):
    r = subprocess.run(["git", "-C", str(HOST_DIR), "add", "-A"], capture_output=True, text=True)
    st = subprocess.run(["git", "-C", str(HOST_DIR), "status", "--porcelain"], capture_output=True, text=True)
    if not st.stdout.strip():
        print("Host repo: nothing new to commit.")
        return
    subprocess.run(["git", "-C", str(HOST_DIR), "commit", "-m", f"CVs for {date}"],
                   capture_output=True, text=True, check=True)
    p = subprocess.run(["git", "-C", str(HOST_DIR), "push", "origin", BRANCH],
                       capture_output=True, text=True)
    if p.returncode != 0:
        print("PUSH FAILED:", p.stderr)
        sys.exit(1)
    print("Host repo: pushed.")


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else __import__("datetime").date.today().isoformat()
    cfg  = json.loads(CONFIG.read_text(encoding="utf-8"))
    key  = str(ROOT / cfg["google"]["key_path"])

    sa_creds = Credentials.from_service_account_file(
        key, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    sh = gspread.authorize(sa_creds).open_by_key(cfg["google"]["sheet_id"])
    ws = sh.worksheet(date)

    run_dir = ROOT / "runs" / date
    slugs = slugs_in_order(run_dir)
    print(f"Auto-detected {len(slugs)} job folder(s) for {date}: {', '.join(slugs)}")

    all_rows = ws.get_all_values()
    link_to_row = {}
    for r, row in enumerate(all_rows[1:], start=2):
        if len(row) > 3 and row[3].strip():
            link_to_row[row[3].strip()] = r
    updates = []

    for i, slug in enumerate(slugs):
        job_dir = run_dir / slug
        row_meta = json.loads((job_dir / "job-row.json").read_text(encoding="utf-8"))
        link = row_meta.get("job_link", "").strip()
        sheet_row = link_to_row.get(link)
        company = row_meta.get("company", slug)
        if not sheet_row:
            print(f"  skip (no sheet row matched): {slug}")
            continue
        print(f"[{i+1}/{len(slugs)}] {company} (row {sheet_row}) ...", flush=True)

        prefix = f"{date}/{slug}"
        en  = job_dir / "resume.pdf"
        de  = job_dir / "resume.de.pdf"
        cov = job_dir / "cover_letter.pdf"

        en_link  = stage(en,  f"{prefix}/resume.pdf")       if en.exists()  else ""
        de_link  = stage(de,  f"{prefix}/resume.de.pdf")    if de.exists()  else ""
        cov_link = stage(cov, f"{prefix}/cover_letter.pdf") if cov.exists() else ""

        updates.append({"range": f"E{sheet_row}:G{sheet_row}", "values": [[
            hl(en_link,  "Resume EN")    if en_link  else "",
            hl(de_link,  "Resume DE")    if de_link  else "",
            hl(cov_link, "Cover Letter") if cov_link else "",
        ]]})

    cluster_urls = stage_library()
    git_push(date)

    ws.batch_update(updates, value_input_option="USER_ENTERED")
    print(f"\nDone - {len(updates)} tailored rows updated.")
    backfill_backlog(sh, cfg, date, cluster_urls)


def stage_library():
    if not MANIFEST.exists():
        print("No library manifest; skipping library.")
        return {}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    urls = {}
    print("\nStaging library resumes:")
    for cluster, meta in manifest.get("clusters", {}).items():
        files = meta.get("files", {})
        en_pdf = ROOT / files.get("pdf_en", "")
        de_pdf = ROOT / files.get("pdf_de", "")
        if not en_pdf.exists():
            print(f"  skip (no pdf): {cluster}")
            continue
        slug = en_pdf.stem
        en_url = stage(en_pdf, f"library/{slug}.pdf")
        de_url = stage(de_pdf, f"library/{slug}.de.pdf") if de_pdf.exists() else ""
        urls[cluster] = {"en": en_url, "de": de_url}
        print(f"  {cluster} -> {slug}.pdf")
    try:
        (ROOT / "library" / "public_links.json").write_text(
            json.dumps(urls, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    return urls


def backfill_backlog(sh, cfg, date, cluster_urls):
    if not cluster_urls:
        return
    try:
        ws = sh.worksheet(cfg["google"].get("backlog_tab", "Backlog"))
    except Exception as e:
        print(f"Backlog tab not found ({e}); skipping.")
        return
    rows = ws.get_all_values()
    updates, n = [], 0
    for r, row in enumerate(rows[1:], start=2):
        if not row or row[0].strip() != date:
            continue
        note = row[9] if len(row) > 9 else ""
        cluster = note.split(" | ")[0].strip()
        u = cluster_urls.get(cluster)
        if not u:
            continue
        updates.append({"range": f"E{r}:F{r}", "values": [[
            hl(u["en"], "Resume EN") if u["en"] else "",
            hl(u["de"], "Resume DE") if u["de"] else "",
        ]]})
        n += 1
    if updates:
        ws.batch_update(updates, value_input_option="USER_ENTERED")
    print(f"Backlog: attached library resume links to {n} row(s) for {date}.")


if __name__ == "__main__":
    main()
