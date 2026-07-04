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

ROOT   = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
BUCKET = "cc-apply"

SLUGS_IN_ORDER = [
    "abacus-medicine-ai-analyst",
    "hoermann-genai-user-research",
    "aihamburg-it-rpa-automation",
    "redcare-data-analyst-finance",
    "nulegal-marketing-community",
    "ostbau-controlling-projekte",
    "volkswagen-bi-entwicklung",
    "transfer-partners-it-ai-ops",
    "upgrade4you-data-scientist",
    "deutsche-boerse-pm-integration",
]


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

    all_rows = ws.get_all_values()
    # Map job link (column D, 0-based index 3) -> sheet row number, so appended
    # runs land on their own rows instead of overwriting earlier ones.
    link_to_row = {}
    for r, row in enumerate(all_rows[1:], start=2):
        if len(row) > 3 and row[3].strip():
            link_to_row[row[3].strip()] = r
    updates  = []

    for i, slug in enumerate(SLUGS_IN_ORDER):
        job_dir = run_dir / slug
        if not job_dir.exists():
            print(f"  skip (no folder): {slug}")
            continue

        row_meta = json.loads((job_dir / "job-row.json").read_text(encoding="utf-8"))
        link = row_meta.get("job_link", "").strip()
        sheet_row = link_to_row.get(link)
        company = row_meta.get("company", slug)
        if not sheet_row:
            print(f"  skip (no sheet row matched): {slug}")
            continue
        print(f"[{i+1}/{len(SLUGS_IN_ORDER)}] {company} (row {sheet_row}) ...", flush=True)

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


if __name__ == "__main__":
    main()
