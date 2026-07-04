"""
tracker.py  -  logs job rows to a Google Sheet, one tab per day + a "Past" archive

Layout:
  - Each day's jobs go to a worksheet named by date, e.g. "2026-06-20".
  - On rollover, any older date tabs are merged into the archive tab ("Past")
    and then deleted, so the sheet always shows: today's tab + Past.

Commands:
  python tracker.py --check                 # verify connection
  python tracker.py --rollover [YYYY-MM-DD] # archive all tabs except today + Past
  python tracker.py --job <job-row.json>    # append one job to today's tab (+ CSV)
  python tracker.py --apply-status <json>   # set a daily row's Status/Notes by job_link
  python tracker.py --apply-result <json>   # log one application: update daily row + append to 'Applied' tab

Every job is ALSO mirrored to runs/tracker.csv.
The "Apply?" column (K) is how you choose which jobs the apply step submits to:
mark a row yes/y/x and run scripts/apply_select.py.
"""

import sys
import csv
import json
import datetime
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
CSV_MIRROR = ROOT / "runs" / "tracker.csv"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

HEADERS = [
    "Date found", "Company", "Role", "Job link",
    "Resume EN", "Resume DE", "Cover letter",
    "Match score", "Status", "Notes", "Apply?",
]

# Column index (0-based) of the "Apply?" column. Mark a row with yes/y/x/true to
# queue it for the apply step. Kept LAST so existing column mappings (E:G links,
# I=Status, J=Notes in upload_public.py) are untouched.
APPLY_COL = HEADERS.index("Apply?")          # 10 -> column K
STATUS_COL = HEADERS.index("Status")         # 8  -> column I
NOTES_COL = HEADERS.index("Notes")           # 9  -> column J
JOBLINK_COL = HEADERS.index("Job link")      # 3  -> column D
APPLY_TRUE = {"yes", "y", "x", "true", "1", "ja", "✓", "✔", "apply"}

# Separate "Applied" tab: a permanent record of everything the apply step submitted,
# so we always know where we applied and with which CV. Not a date tab, so rollover
# preserves it automatically (rollover only archives YYYY-MM-DD tabs).
APPLIED_HEADERS = [
    "Applied at", "Company", "Role", "Platform", "Job link",
    "CV used", "CV link", "Cover letter", "Status", "Confirmation", "Notes",
]


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def open_spreadsheet(cfg):
    import gspread
    from google.oauth2.service_account import Credentials

    g = cfg["google"]
    creds = Credentials.from_service_account_file(
        str(ROOT / g["key_path"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    return gspread.authorize(creds).open_by_key(g["sheet_id"])


def get_or_create_ws(sh, title):
    import gspread
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=1000, cols=len(HEADERS))
    if ws.row_values(1) != HEADERS:
        ws.update([HEADERS], "A1")
    return ws


def get_or_create_headed(sh, title, headers):
    """Like get_or_create_ws but for an arbitrary header set (e.g. the Applied tab)."""
    import gspread
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=2000, cols=len(headers))
    if ws.row_values(1) != headers:
        ws.update([headers], "A1")
    return ws


def row_from_job(job):
    return [
        job.get("date", datetime.date.today().isoformat()),
        job.get("company", ""), job.get("role", ""), job.get("job_link", ""),
        job.get("resume_en", ""), job.get("resume_de", ""), job.get("cover_letter", ""),
        job.get("match_score", ""), job.get("status", "New"), job.get("notes", ""),
        job.get("apply", ""),
    ]


def mirror_csv(row):
    CSV_MIRROR.parent.mkdir(parents=True, exist_ok=True)
    new = not CSV_MIRROR.exists()
    with CSV_MIRROR.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADERS)
        w.writerow(row)


def col_letter(idx0):
    """0-based column index -> A1 letter (0->A, 10->K)."""
    s, n = "", idx0 + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def apply_status(cfg, payload):
    """Mark a job's row after the apply step. payload keys:
      date      - the daily tab (YYYY-MM-DD)
      job_link  - raw URL used to locate the row (must match column D)
      status    - e.g. 'Applied (auto)' or 'Needs manual'
      note      - text appended to the Notes cell (e.g. reason / timestamp / screenshot path)
    Locates the row by exact job_link match and updates Status + Notes.
    """
    sh = open_spreadsheet(cfg)
    ws = sh.worksheet(payload["date"])
    rows = ws.get_all_values()
    target = payload.get("job_link", "").strip()
    for i, row in enumerate(rows[1:], start=2):  # row 1 = header
        cell = row[JOBLINK_COL] if len(row) > JOBLINK_COL else ""
        if cell.strip() == target and target:
            existing_note = row[NOTES_COL] if len(row) > NOTES_COL else ""
            new_note = (existing_note + " | " + payload["note"]).strip(" |") if payload.get("note") else existing_note
            ws.update([[payload.get("status", "")]], f"{col_letter(STATUS_COL)}{i}",
                      value_input_option="USER_ENTERED")
            ws.update([[new_note]], f"{col_letter(NOTES_COL)}{i}",
                      value_input_option="USER_ENTERED")
            print(f"Row {i} updated -> status='{payload.get('status','')}'")
            return
    print(f"No row matched job_link={target!r} on tab {payload['date']}")


def apply_result(cfg, payload):
    """One call per applied/attempted job. Does two things:
      1. Updates the daily tab row (Status + Notes) by job_link.
      2. Appends a permanent record row to the 'Applied' tab.
    payload keys: date, job_link, status, note, company, role, platform,
      cv_used (EN/DE), cv_link, cover_letter, confirmation, applied_at.
    """
    sh = open_spreadsheet(cfg)
    # 1. daily-row status update (best effort, reuse the same matching logic)
    try:
        ws = sh.worksheet(payload["date"])
        rows = ws.get_all_values()
        target = payload.get("job_link", "").strip()
        for i, row in enumerate(rows[1:], start=2):
            cell = row[JOBLINK_COL] if len(row) > JOBLINK_COL else ""
            if cell.strip() == target and target:
                existing = row[NOTES_COL] if len(row) > NOTES_COL else ""
                new_note = (existing + " | " + payload["note"]).strip(" |") if payload.get("note") else existing
                ws.update([[payload.get("status", "")]], f"{col_letter(STATUS_COL)}{i}", value_input_option="USER_ENTERED")
                ws.update([[new_note]], f"{col_letter(NOTES_COL)}{i}", value_input_option="USER_ENTERED")
                break
    except Exception as e:
        print(f"(daily-row update skipped: {e})")
    # 2. permanent Applied-tab record
    applied = get_or_create_headed(sh, cfg["google"].get("applied_tab", "Applied"), APPLIED_HEADERS)
    applied.append_row([
        payload.get("applied_at", datetime.datetime.now().isoformat(timespec="minutes")),
        payload.get("company", ""), payload.get("role", ""), payload.get("platform", ""),
        payload.get("job_link", ""), payload.get("cv_used", ""), payload.get("cv_link", ""),
        payload.get("cover_letter", ""), payload.get("status", ""),
        payload.get("confirmation", ""), payload.get("note", ""),
    ], value_input_option="USER_ENTERED")
    print(f"Applied-tab record + daily row updated: {payload.get('company')} / {payload.get('role')} -> {payload.get('status')}")


def rollover(cfg, today):
    """Merge all date tabs that are not `today` into the archive tab, then delete them.
    The archive tab and the Backlog tab are never touched."""
    sh = open_spreadsheet(cfg)
    archive_title = cfg["google"].get("archive_tab", "Past")
    backlog_title = cfg["google"].get("backlog_tab", "Backlog")
    archive = get_or_create_ws(sh, archive_title)
    moved = 0
    for ws in sh.worksheets():
        title = ws.title
        # Only archive OLD daily date tabs (YYYY-MM-DD). Preserve today's tab,
        # Past, Backlog, and any custom tab (e.g. "Tech Picks").
        if not DATE_RE.match(title) or title == today:
            continue
        # archive any non-today tab that has data (date tabs and the old "Jobs" tab)
        rows = ws.get_all_values()
        data = [r for r in rows[1:] if any(c.strip() for c in r)] if rows else []
        if data:
            archive.append_rows(data, value_input_option="USER_ENTERED")
            moved += len(data)
        sh.del_worksheet(ws)
    # make sure today's tab exists after cleanup
    get_or_create_ws(sh, today)
    print(f"Rollover done: archived {moved} row(s) into '{archive_title}'. Active tab: '{today}'.")


def main():
    cfg = load_config()

    if "--check" in sys.argv:
        sh = open_spreadsheet(cfg)
        print(f"Connected. Spreadsheet: '{sh.title}'. Tabs: {[w.title for w in sh.worksheets()]}")
        return

    if "--rollover" in sys.argv:
        i = sys.argv.index("--rollover")
        today = sys.argv[i + 1] if len(sys.argv) > i + 1 and DATE_RE.match(sys.argv[i + 1]) \
            else datetime.date.today().isoformat()
        rollover(cfg, today)
        return

    if "--backlog-from" in sys.argv:
        ranked_path = Path(sys.argv[sys.argv.index("--backlog-from") + 1])
        ranked = json.loads(ranked_path.read_text(encoding="utf-8"))
        backlog = [x for x in ranked if x.get("bucket") == "backlog"]
        date = ranked_path.parent.name
        # near-miss = backlog jobs scoring within `margin` of the lowest tailored job
        tailor_scores = [x.get("score", 0) for x in ranked if x.get("bucket") == "tailor"]
        cutoff = min(tailor_scores) if tailor_scores else None
        margin = cfg["filters"].get("near_miss_margin", 0.04)

        rows, near_idx = [], []
        for x in backlog:
            near = cutoff is not None and x.get("score", 0) >= cutoff - margin
            if near:
                near_idx.append(len(rows))
            note = (f"{x.get('cluster','')} | score {x.get('score','')}"
                    + (" [WATCH]" if x.get("watchlist") else "")
                    + (" [DE-req]" if x.get("german_required") else "")
                    + (" *** NEAR-MISS, could be top 10 ***" if near else ""))
            rows.append([
                date, x.get("company", ""), x.get("title", ""), x.get("link", ""),
                # Resume EN/DE/Cover left blank here; upload_public.py step 4b attaches
                # the matching (untailored) library cluster resume links, read via the
                # cluster in the note column below.
                "", "", "",
                str(x.get("match_estimate", "")), "Backlog", note,
            ])
        if not rows:
            print("No backlog jobs to log.")
            return
        sh = open_spreadsheet(cfg)
        ws = get_or_create_ws(sh, cfg["google"].get("backlog_tab", "Backlog"))
        # Insert this run's backlog at the TOP (row 2, just under the header) so the
        # newest entries are always first; existing rows shift down.
        start = 2
        ws.insert_rows(rows, row=start, value_input_option="USER_ENTERED")
        # red-highlight the near-miss rows
        red = {"backgroundColor": {"red": 0.96, "green": 0.80, "blue": 0.80}}
        for i in near_idx:
            r = start + i
            ws.format(f"A{r}:J{r}", red)
        print(f"Logged {len(rows)} backlog job(s) at TOP of '{ws.title}' ({len(near_idx)} near-miss, marked red).")
        return

    if "--apply-status" in sys.argv:
        payload = json.loads(Path(sys.argv[sys.argv.index("--apply-status") + 1]).read_text(encoding="utf-8"))
        apply_status(cfg, payload)
        return

    if "--apply-result" in sys.argv:
        payload = json.loads(Path(sys.argv[sys.argv.index("--apply-result") + 1]).read_text(encoding="utf-8"))
        apply_result(cfg, payload)
        return

    if "--job" in sys.argv:
        job_path = Path(sys.argv[sys.argv.index("--job") + 1])
        job = json.loads(job_path.read_text(encoding="utf-8"))
        row = row_from_job(job)
        mirror_csv(row)
        today = job.get("date", datetime.date.today().isoformat())
        try:
            sh = open_spreadsheet(cfg)
            ws = get_or_create_ws(sh, today)
            ws.append_row(row, value_input_option="USER_ENTERED")
            print(f"Logged to tab '{today}' + CSV: {job.get('company')} / {job.get('role')}")
        except Exception as e:
            print(f"Sheet append failed ({e}); row saved to {CSV_MIRROR}")
        return

    print(__doc__)


if __name__ == "__main__":
    main()
