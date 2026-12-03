"""Prepare repeat-run updates for one verified private Google tracker."""

import argparse
import json
from copy import deepcopy
from datetime import date
from pathlib import Path

from search_plan import HEADERS, posting_key, tracker_rows


TABS = ("Main", "Backup", "Applied")
ACTIVE_CHECKBOXES = ("Applied", "Spotlight")
CELL_FIELDS = ("userEnteredValue", "userEnteredFormat", "textFormatRuns", "note", "dataValidation")
DOCUMENT_HEADERS = {"resume", "resume en", "resume de", "résumé", "résumé en", "résumé de", "cover letter",
                    "cover letter en", "cover letter de", "resume tex", "resume en tex", "resume de tex",
                    "cover letter tex", "cover letter en tex", "cover letter de tex"}


def cell_value(cell):
    if isinstance(cell, dict):
        return next(iter(cell.get("userEnteredValue", {}).values()), "")
    return cell


def cell_link(cell):
    return (cell.get("hyperlink") or cell_value(cell)) if isinstance(cell, dict) else cell


def checked(cell):
    value = cell_value(cell)
    return value is True or (isinstance(value, str) and value.strip().casefold() == "true")


def cell_data(cell):
    if isinstance(cell, dict):
        value = {key: cell[key] for key in CELL_FIELDS if key in cell}
        if cell.get("hyperlink") and "stringValue" in value.get("userEnteredValue", {}) and not value.get("textFormatRuns"):
            value = deepcopy(value)
            value.setdefault("userEnteredFormat", {}).setdefault("textFormat", {}).setdefault("link", {"uri": cell["hyperlink"]})
        return value
    if cell is None or cell == "":
        return {}
    if type(cell) is bool:
        return {"userEnteredValue": {"boolValue": cell}}
    if type(cell) in (int, float):
        return {"userEnteredValue": {"numberValue": cell}}
    if not isinstance(cell, str):
        raise ValueError("Tracker cells must contain text, a number, a checkbox, or Sheets cell data")
    return {"userEnteredValue": {"stringValue": cell}}


def read_tab(table):
    if not any(cell_value(cell) not in (None, "") for row in table for cell in row):
        return [], [], 0, 0
    header_row = next((index for index, row in enumerate(table) if any(cell_value(cell) == "Job link" for cell in row)), None)
    if header_row is None:
        raise ValueError("Could not find the Job link heading in an existing tracker tab")
    headers = [str(cell_value(cell) or "").strip() for cell in table[header_row]]
    first_col = next(index for index, header in enumerate(headers) if header)
    headers = headers[first_col:]
    while headers and not headers[-1]:
        headers.pop()
    if not headers or "Job link" not in headers or "" in headers or len({header_key(h) for h in headers}) != len(headers):
        raise ValueError("Tracker headers must be distinct and include Job link")
    records = []
    for row in table[header_row + 1:]:
        row = row[first_col:]
        if any(cell_data(cell) for cell in row[len(headers):]):
            raise ValueError("A tracker row contains cells under an unnamed column")
        record = dict(zip(headers, row))
        if any(cell_value(cell) not in (None, "") or (isinstance(cell, dict) and cell.get("note")) for cell in row):
            # Validate existing rows before any move so a malformed identity cannot lose a row.
            posting_key(cell_link(record.get("Job link")))
            records.append(record)
    return headers, records, header_row, first_col


def job_key(row):
    return posting_key(cell_link(row["Job link"]))


def extend_headers(target, names):
    for name in names:
        if name not in target:
            target.append(name)


def header_key(name):
    key = name.casefold().replace("résumé", "resume")
    return "notes" if key == "your notes" else key


def prepare_tracker(tabs, *, applied_on, plan=None, spotlight_done=()):
    """Use a fresh Sheet snapshot. A plan rolls over Main only after the search succeeds."""
    applied_on = date.fromisoformat(applied_on).isoformat()
    original = {name: read_tab(tabs.get(name, [])) for name in TABS}
    main = original["Main"][1]
    backup = original["Backup"][1]
    applied = original["Applied"][1]
    previously_seen = {job_key(row) for name in TABS for row in original[name][1]}
    applied_keys = {job_key(row) for row in applied}
    ack = {posting_key(link) for link in spotlight_done}
    spotlight = []
    newly_applied = []
    remaining = []
    for row in main:
        key = job_key(row)
        if checked(row.get("Spotlight")) and key not in ack:
            spotlight.append({
                "link": cell_link(row["Job link"]), "company": cell_value(row.get("Company")),
                "role": cell_value(row.get("Role")),
                "documents": {heading: cell_link(value) for heading, value in row.items()
                              if heading.casefold() in DOCUMENT_HEADERS and cell_link(value)},
            })
        if checked(row.get("Applied")) and key not in applied_keys:
            newly_applied.append({**row, "Status": "Applied", "Applied at": applied_on})
            applied_keys.add(key)
        elif not checked(row.get("Applied")):
            remaining.append({**row, "Spotlight": False} if key in ack else row)

    # Keep the sheet unchanged until requested downloads have been verified.
    if spotlight:
        return {"spreadsheet": None, "spotlight": spotlight, "seen_links": sorted(previously_seen)}

    if plan is not None:
        if plan.get("version") != 1:
            raise ValueError("Expected the saved NightCrawler search plan")
        next_rows = tracker_rows(plan)
        planned_main = read_tab(next_rows["Main"])[1]
        planned_backup = read_tab(next_rows["Backup"])[1]
        by_key = {job_key(row): row for row in remaining}
        next_main = []
        for row in planned_main:
            key = job_key(row)
            if key in by_key:
                next_main.append(by_key.pop(key))
            elif key not in previously_seen:
                next_main.append(row)
        rolled = list(by_key.values())
        additions = [row for row in planned_backup if job_key(row) not in previously_seen]
        old_backup = [row for row in backup if job_key(row) not in by_key]
        remaining, backup = next_main, rolled + additions + old_backup

    records_by_tab = {"Main": remaining, "Backup": backup, "Applied": newly_applied + applied}
    result = {}
    for name, records in records_by_tab.items():
        existing, _, header_row, first_col = original[name]
        headers = list(existing or HEADERS)
        if name == "Main":
            extend_headers(headers, ACTIVE_CHECKBOXES)
            # Write actual booleans. Blank cells with a checkbox rule alone are harder to reconcile.
            records = [{**row, **{c: checked(row.get(c)) for c in ACTIVE_CHECKBOXES}} for row in records]
        else:
            records = [{k: value for k, value in row.items() if k not in ACTIVE_CHECKBOXES} for row in records]
            if name == "Applied":
                extend_headers(headers, ("Applied at",))
        aliases = {header_key(label) for label in headers}
        matrix = []
        for row in records:
            mapped = {}
            for label, value in row.items():
                key = header_key(label)
                if key not in aliases and (cell_value(value) not in (None, "") or (isinstance(value, dict) and value.get("note"))):
                    headers.append(label)
                    aliases.add(key)
                if key not in mapped or cell_value(mapped[key]) in (None, ""):
                    mapped[key] = value
            matrix.append(mapped)
        padding = [""] * first_col
        result[name] = [*tabs.get(name, [])[:header_row], padding + headers,
                        *[padding + [row.get(header_key(label), "") for label in headers] for row in matrix]]
    return {"spreadsheet": result, "spotlight": [], "seen_links": sorted(previously_seen)}


def sheets_update(spreadsheet_id, sheet_specs, old_tabs, result):
    """Build one batch for rollover, including native checkboxes and stale-row cleanup."""
    sheet_ids = [sheet_specs[name]["sheetId"] for name in TABS]
    if any(type(sheet_id) is not int or sheet_id < 0 for sheet_id in sheet_ids) or len(set(sheet_ids)) != len(TABS):
        raise ValueError("Main, Backup and Applied must be distinct verified sheets")
    requests = []
    for name in TABS:
        current = old_tabs.get(name, [])
        table = result[name]
        _, _, header_row, first_col = read_tab(table)
        spec = sheet_specs[name]
        sheet_id = spec["sheetId"]
        row_count = max(len(current), len(table), header_row + 2)
        col_count = max(len(current[header_row]) if len(current) > header_row else 0, len(table[header_row]))
        grid = spec["gridProperties"]
        for dimension, needed, capacity in (("ROWS", row_count, grid["rowCount"]),
                                             ("COLUMNS", col_count, grid["columnCount"])):
            if needed > capacity:
                requests.append({"appendDimension": {"sheetId": sheet_id, "dimension": dimension,
                                                    "length": needed - capacity}})
        rows = [[cell_data(cell) for cell in row[first_col:]] for row in table[header_row:]]
        # Header formatting and annotations belong to the existing Sheet.
        if len(current) > header_row:
            for col, cell in enumerate(current[header_row][first_col:]):
                if col < len(rows[0]) and cell_value(cell) == table[header_row][first_col + col]:
                    rows[0][col] = cell_data(cell)
        requests.append({"updateCells": {
            "range": {"sheetId": sheet_id, "startRowIndex": header_row, "endRowIndex": row_count,
                      "startColumnIndex": first_col, "endColumnIndex": col_count},
            "rows": [{"values": row} for row in rows],
            "fields": ",".join(CELL_FIELDS),
        }})
        if name == "Main":
            for label in ACTIVE_CHECKBOXES:
                col = table[header_row].index(label)
                requests.append({"setDataValidation": {
                    "range": {"sheetId": sheet_id, "startRowIndex": header_row + 1, "endRowIndex": max(header_row + 2, len(table)),
                              "startColumnIndex": col, "endColumnIndex": col + 1},
                    "rule": {"condition": {"type": "BOOLEAN"}, "strict": True, "showCustomUi": True},
                }})
    return {"spreadsheetId": spreadsheet_id, "requests": requests}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Fresh private Sheets snapshot and optional saved search plan")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = prepare_tracker(data["tabs"], applied_on=data["applied_on"], plan=data.get("plan"),
                                 spotlight_done=data.get("spotlight_done", ()))
        result["write"] = (sheets_update(data["spreadsheet_id"], data["sheet_specs"], data["tabs"], result["spreadsheet"])
                           if result["spreadsheet"] is not None else None)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"Cannot prepare tracker sync: {error}\n")
