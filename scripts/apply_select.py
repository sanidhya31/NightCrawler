"""
apply_select.py  -  build the apply queue from the daily sheet.

Reads today's tab, finds rows where the "Apply?" column (K) is marked
(yes/y/x/true/ja/checkmark), matches each to its run folder by exact Job-link URL,
and writes runs/<date>/apply-queue.json with the local PDF paths and JD file the
apply step needs. Watchlist companies are excluded automatically.

Usage:
  python apply_select.py [YYYY-MM-DD]
"""

import sys
import json
import shutil
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
APPLY_TRUE = {"yes", "y", "x", "true", "1", "ja", "✓", "✔", "apply"}


def cv_base(cfg):
    """Base URL for hosted CV PDFs = the private GitHub repo (config.github).
    /raw/ serves application/pdf so the file opens in the browser PDF viewer.
    Replaced the GCS bucket after its billing closed. See upload_github.py."""
    gh = cfg.get("github", {})
    return f"https://github.com/{gh.get('owner','')}/{gh.get('repo','')}/raw/{gh.get('branch','main')}"


def platform_of(url):
    u = url.lower()
    if "linkedin." in u:
        return "LinkedIn"
    if "stepstone." in u:
        return "StepStone"
    if "xing." in u:
        return "XING"
    if "indeed." in u:
        return "Indeed"
    return "external"


def load_cfg():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def open_sheet(cfg):
    import gspread
    from google.oauth2.service_account import Credentials
    creds = Credentials.from_service_account_file(
        str(ROOT / cfg["google"]["key_path"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    return gspread.authorize(creds).open_by_key(cfg["google"]["sheet_id"])


def index_run_folders(date):
    """Map job_link -> {slug, dir, job-row fields} for every delivered job folder."""
    run_dir = ROOT / "runs" / date
    by_link = {}
    for jr in run_dir.glob("*/job-row.json"):
        try:
            row = json.loads(jr.read_text(encoding="utf-8"))
        except Exception:
            continue
        link = (row.get("job_link") or "").strip()
        if link:
            by_link[link] = {"slug": jr.parent.name, "dir": jr.parent, "row": row}
    return by_link


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
    cfg = load_cfg()
    cvb = cv_base(cfg)
    watchlist = [w.lower() for w in cfg["filters"].get("watchlist_flag", [])]

    sh = open_sheet(cfg)
    ws = sh.worksheet(date)
    rows = ws.get_all_values()
    header = rows[0]
    col = {name: i for i, name in enumerate(header)}
    need = ["Apply?", "Job link", "Company", "Role"]
    missing = [c for c in need if c not in col]
    if missing:
        print(f"Sheet '{date}' is missing column(s): {missing}. Run a rollover so headers are current.")
        sys.exit(1)

    # Staging dir the browser session is allowed to upload FROM (must be connected once).
    upload_dir = Path(cfg.get("apply", {}).get("upload_dir") or (ROOT / "upload-staging"))

    by_link = index_run_folders(date)
    queue, skipped = [], []

    for r in rows[1:]:
        if len(r) <= col["Apply?"]:
            continue
        mark = r[col["Apply?"]].strip().lower()
        if mark not in APPLY_TRUE:
            continue
        company = r[col["Company"]].strip()
        role = r[col["Role"]].strip()
        link = r[col["Job link"]].strip()
        if any(w in company.lower() for w in watchlist):
            skipped.append((company, role, "watchlist - excluded from auto-apply"))
            continue
        hit = by_link.get(link)
        if not hit:
            skipped.append((company, role, "no matching run folder for this job link"))
            continue
        d = hit["dir"]
        slug = hit["slug"]
        # Stage the 3 PDFs into the connected upload_dir so the browser can attach them.
        stage = upload_dir / date / slug
        stage.mkdir(parents=True, exist_ok=True)
        staged = {}
        for fname in ("resume.pdf", "resume.de.pdf", "cover_letter.pdf"):
            src = d / fname
            if src.exists():
                dst = stage / fname
                shutil.copy2(src, dst)
                staged[fname] = str(dst)
        queue.append({
            "company": company,
            "role": role,
            "job_link": link,
            "platform": platform_of(link),
            "slug": slug,
            "resume_en": str(d / "resume.pdf"),
            "resume_de": str(d / "resume.de.pdf"),
            "cover_letter": str(d / "cover_letter.pdf"),
            # paths the apply step uploads FROM (inside the connected upload_dir):
            "resume_en_upload": staged.get("resume.pdf", ""),
            "resume_de_upload": staged.get("resume.de.pdf", ""),
            "cover_letter_upload": staged.get("cover_letter.pdf", ""),
            "job_md": str(d / "job.md"),
            "confirmation_png": str(d / "apply-confirmation.png"),
            # private GitHub raw links (published in nightly step 4b) for the Applied-tab record
            "resume_en_url": f"{cvb}/{date}/{slug}/resume.pdf",
            "resume_de_url": f"{cvb}/{date}/{slug}/resume.de.pdf",
            "cover_letter_url": f"{cvb}/{date}/{slug}/cover_letter.pdf",
            "notes": r[col["Notes"]].strip() if "Notes" in col and len(r) > col["Notes"] else "",
        })

    out = ROOT / "runs" / date / "apply-queue.json"
    out.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Apply queue: {len(queue)} job(s) -> {out}")
    for q in queue:
        print(f"  - {q['company']} / {q['role']}  [{q['slug']}]")
    if skipped:
        print(f"\nSkipped {len(skipped)}:")
        for c, role, why in skipped:
            print(f"  - {c} / {role}: {why}")


if __name__ == "__main__":
    main()
