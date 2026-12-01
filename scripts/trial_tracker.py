"""Prepare a first-trial Google Sheets write without taking credentials."""

import argparse
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


HEADERS = [
    "Date found", "Company", "Role", "Job link", "Resume EN", "Resume DE",
    "Cover letter", "Match score", "Status", "Notes", "Apply?", "Location",
]


def normalized_rows(table):
    rows = []
    for row in table:
        end = len(row)
        while end and row[end - 1] == "":
            end -= 1
        rows.append(tuple(row[:end]))
    while rows and not rows[-1]:
        rows.pop()
    return rows


def job_text(job, key, *, optional=False):
    value = job.get(key, "")
    if not isinstance(value, str) or (not value.strip() and not optional):
        raise ValueError(f"Expected text for {key}")
    return value.strip()[:500]


def trial_write(*, spreadsheet_id, sheet_id, found_on, jobs, existing_rows):
    """Write a dedicated empty trial block, or confirm an identical readback."""
    if not isinstance(spreadsheet_id, str) or not spreadsheet_id or not all(
        c.isascii() and (c.isalnum() or c in "_-") for c in spreadsheet_id
    ):
        raise ValueError("Invalid spreadsheet ID")
    if type(sheet_id) is not int or sheet_id < 0:
        raise ValueError("Invalid tab ID")
    if not isinstance(existing_rows, list) or not all(isinstance(row, list) for row in existing_rows):
        raise ValueError("Expected the current trial cell values")
    found = date.fromisoformat(found_on).isoformat()
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 3:
        raise ValueError("Provide one to three verified trial results")

    rows = [HEADERS]
    seen = set()
    for job in jobs:
        url = str(job.get("link", "")).strip()
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or any(c.isspace() or ord(c) < 32 for c in url) or len(url) > 2048
        ):
            raise ValueError("Expected a valid HTTPS posting link")
        key = parsed._replace(fragment="").geturl()
        if key in seen:
            continue
        seen.add(key)
        rows.append([
            found, job_text(job, "companyName"), job_text(job, "title"), url,
            "", "", "", "", "New", "", "", job_text(job, "location", optional=True),
        ])

    readback = normalized_rows(existing_rows)
    expected = normalized_rows(rows)
    verified = readback == expected
    if readback and readback != [tuple(HEADERS)] and not verified:
        raise ValueError("The trial block already has different data; keep it intact")
    payload = None
    if not verified:
        start = 1 if readback else 0
        payload = {
            "spreadsheetId": spreadsheet_id,
            "requests": [{"updateCells": {
                "start": {"sheetId": sheet_id, "rowIndex": start, "columnIndex": 0},
                "rows": [{"values": [{"userEnteredValue": {"stringValue": value}} for value in row]} for row in rows[start:]],
                "fields": "userEnteredValue",
            }}],
        }
    return {
        "read_range": "A1:L4",
        "expected_rows": rows,
        "verified": verified,
        "write": payload,
        "tracker_url": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/edit#gid={sheet_id}",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local JSON containing verified IDs, jobs and current sheet values")
    args = parser.parse_args()
    try:
        print(json.dumps(trial_write(**json.loads(args.input.read_text(encoding="utf-8"))), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"Cannot prepare trial rows: {error}\n")
