"""
upload_public.py  -  upload a date's job PDFs to Google Cloud Storage (cc-apply bucket),
                     then update the sheet with clickable public HYPERLINK formulas.

GCS public URL: https://storage.googleapis.com/cc-apply/<date>/<slug>/filename.pdf
No Drive Desktop, no OAuth2, no quota issues — service account has full GCS access.

Usage:
  python upload_public.py <YYYY-MM-DD>
"""

import sys
import json
import gspread
from pathlib import Path
from google.oauth2.service_account import Credentials
from google.cloud import storage as gcs

ROOT     = Path(__file__).resolve().parent.parent
CONFIG   = ROOT / "config.json"
BUCKET   = "cc-apply"
MANIFEST = ROOT / "library" / "manifest.json"

def slugs_in_order(run_dir):
    """Derive this date's job slugs automatically: every subfolder with a
    job-row.json is a delivered job; rank order comes from ranked.json
    (matched by job link). No manual list to maintain."""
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


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else __import__("datetime").date.today().isoformat()
    cfg  = json.loads(CONFIG.read_text(encoding="utf-8"))
    key  = str(ROOT / cfg["google"]["key_path"])

    sa_creds = Credentials.from_service_account_file(
        key,
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    gcs_client = gcs.Client.from_service_account_json(key)
    bucket     = gcs_client.bucket(BUCKET)

    sh = gspread.authorize(sa_creds).open_by_key(cfg["google"]["sheet_id"])
    ws = sh.worksheet(date)

    run_dir = ROOT / "runs" / date

    def upload(local_path, blob_name):
        blob = bucket.blob(blob_name)
        blob.upload_from_filename(str(local_path), content_type="application/pdf")
        # Bucket uses uniform public access — no per-object ACL needed
        return f"https://storage.googleapis.com/{BUCKET}/{blob_name}"

    def hl(url, label):
        return f'=HYPERLINK("{url}","{label}")'

    slugs = slugs_in_order(run_dir)
    print(f"Auto-detected {len(slugs)} job folder(s) for {date}: {', '.join(slugs)}")

    all_rows = ws.get_all_values()
    # Map job link (column D, 0-based index 3) -> sheet row number, so appended
    # runs land on their own rows instead of overwriting earlier ones.
    link_to_row = {}
    for r, row in enumerate(all_rows[1:], start=2):
        if len(row) > 3 and row[3].strip():
            link_to_row[row[3].strip()] = r
    updates  = []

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

        en_link  = upload(en,  f"{prefix}/resume.pdf")         if en.exists()  else ""
        de_link  = upload(de,  f"{prefix}/resume.de.pdf")      if de.exists()  else ""
        cov_link = upload(cov, f"{prefix}/cover_letter.pdf")   if cov.exists() else ""

        updates.append({"range": f"E{sheet_row}:G{sheet_row}", "values": [[
            hl(en_link,  "Resume EN")    if en_link  else "",
            hl(de_link,  "Resume DE")    if de_link  else "",
            hl(cov_link, "Cover Letter") if cov_link else "",
        ]]})
        print(f"  EN: {en_link}")

    ws.batch_update(updates, value_input_option="USER_ENTERED")
    print(f"\nDone — {len(updates)} rows updated.")

    # --- library cluster resumes: publish once + attach to this date's backlog rows ---
    cluster_urls = upload_library(upload)
    backfill_backlog(sh, cfg, date, cluster_urls, hl)


def upload_library(upload):
    """Publish each library cluster resume (EN + DE) to a stable public path
    gs://cc-apply/library/<slug>.pdf so backlog jobs can reuse them without
    tailoring. Returns {cluster_name: {"en": url, "de": url}}."""
    if not MANIFEST.exists():
        print("No library manifest; skipping library upload.")
        return {}
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    urls = {}
    print("\nPublishing library resumes:")
    for cluster, meta in manifest.get("clusters", {}).items():
        files = meta.get("files", {})
        en_pdf = ROOT / files.get("pdf_en", "")
        de_pdf = ROOT / files.get("pdf_de", "")
        if not en_pdf.exists():
            print(f"  skip (no pdf): {cluster}")
            continue
        slug = en_pdf.stem  # e.g. "ai-no-code-building"
        en_url = upload(en_pdf, f"library/{slug}.pdf")
        de_url = upload(de_pdf, f"library/{slug}.de.pdf") if de_pdf.exists() else ""
        urls[cluster] = {"en": en_url, "de": de_url}
        print(f"  {cluster} -> {slug}.pdf")
    # persist for reference (library/ is gitignored)
    try:
        (ROOT / "library" / "public_links.json").write_text(
            json.dumps(urls, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    return urls


def backfill_backlog(sh, cfg, date, cluster_urls, hl):
    """Attach the matching library resume links to this date's Backlog rows.
    Backlog jobs are NOT tailored: they reuse the cluster resume (EN col E,
    DE col F). Cover letter (col G) stays blank. Cluster is read from the note
    column (col J), which is written as '<cluster> | score ...'."""
    if not cluster_urls:
        return
    try:
        ws = sh.worksheet(cfg["google"].get("backlog_tab", "Backlog"))
    except Exception as e:
        print(f"Backlog tab not found ({e}); skipping backlog links.")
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
