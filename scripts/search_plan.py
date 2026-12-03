"""Split scored search results into a drafting shortlist and a link-only backup."""

import argparse
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

SHORTLIST_LIMIT = 10
GENERIC_WORDS = set("a an and at for in of the und für im m w d f all genders junior senior werkstudent working student intern internship remote hybrid job".split())
HEADERS = [
    "Date found", "Company", "Role", "Job link", "Resume EN", "Resume DE", "Cover letter",
    "Match score", "Status", "Notes", "Apply?", "Location", "Posted", "Cover letter EN",
]


def posting_key(link):
    if not isinstance(link, str) or len(link) > 2048 or any(c.isspace() or ord(c) < 32 for c in link):
        raise ValueError("Expected a valid HTTPS posting link")
    parsed = urlsplit(link)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Expected a valid HTTPS posting link")
    host = parsed.hostname.lower()
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        view = re.fullmatch(r"/jobs/view/(?:[^/]*-)?(\d+)/?", parsed.path)
        if view:
            return f"https://www.linkedin.com/jobs/view/{view[1]}"
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if not k.startswith("utm_")]
    return parsed._replace(netloc=parsed.netloc.lower(), query=urlencode(query), fragment="").geturl()


def posted_time(value):
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)
    if not isinstance(value, str):
        raise ValueError("Normalize posting dates to ISO dates or timestamps")
    posted = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return posted.astimezone(timezone.utc) if posted.tzinfo else posted.replace(tzinfo=timezone.utc)


def keywords(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - GENERIC_WORDS


def closest_resume(job, main):
    words = keywords(job["title"])
    tags = set(job["role_tags"])
    scores = []
    for candidate in main:
        other = keywords(candidate["title"])
        shared_tags = tags.intersection(candidate["role_tags"])
        shared_words = words & other
        if shared_tags or len(shared_words) >= 2 or (words and words == other):
            scores.append(((len(shared_tags), len(shared_words)), candidate["id"]))
    return max(scores, key=lambda match: match[0])[1] if scores else ""


def plan_search(jobs, *, found_on, order="newest", seen_links=()):
    """Use the model's compact filter and fit assessments, never application drafts."""
    if not isinstance(jobs, list) or order not in ("newest", "fit", "provided"):
        raise ValueError("Expected job results and a supported display order")
    found = date.fromisoformat(found_on).isoformat()
    seen = {posting_key(link) for link in seen_links}
    unique = {}
    timestamps = {}
    previously_seen = set()
    for job in jobs:
        link = job["link"].strip()
        key = posting_key(link)
        if key in seen:
            previously_seen.add(key)
            continue
        if type(job["matches_filters"]) is not bool or type(job["fit"]) is not int or not 0 <= job["fit"] <= 100:
            raise ValueError("Expected a filter decision and a fit score from 0 to 100")
        if not all(isinstance(job.get(k), str) and job[k].strip() for k in ("title", "companyName")):
            raise ValueError("Expected job title and employer")
        if not isinstance(job.get("location", ""), str):
            raise ValueError("Expected a job location as text")
        tags = job.get("role_tags", [])
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise ValueError("Expected role tags as text")
        posted = posted_time(job.get("postedAt"))
        item = {
            "id": hashlib.sha256(key.encode()).hexdigest()[:24],
            "link": link,
            "title": job["title"].strip(),
            "companyName": job["companyName"].strip(),
            "location": job.get("location", ""),
            "postedAt": posted.isoformat() if job.get("postedAt") else "",
            "matches_filters": job["matches_filters"],
            "fit": job["fit"],
            "role_tags": sorted({tag.strip().casefold() for tag in tags if tag.strip()}),
        }
        previous = unique.get(key)
        if previous is None or (item["matches_filters"], item["fit"], posted) > (
            previous["matches_filters"], previous["fit"], timestamps[previous["id"]],
        ):
            unique[key] = item
            timestamps[item["id"]] = posted

    def fit_order(job):
        return job["fit"], timestamps[job["id"]]

    items = list(unique.values())
    eligible = [job for job in items if job["matches_filters"]]
    selected = sorted(eligible, key=fit_order, reverse=True)[:SHORTLIST_LIMIT]
    selected_ids = {job["id"] for job in selected}
    main = selected if order == "fit" else [job for job in items if job["id"] in selected_ids]
    backup = [job for job in items if job["id"] not in selected_ids]
    if order == "newest":
        main.sort(key=lambda job: timestamps[job["id"]], reverse=True)
        backup.sort(key=lambda job: timestamps[job["id"]], reverse=True)
    elif order == "fit":
        backup.sort(key=fit_order, reverse=True)
    for job in backup:
        job["resume_from"] = closest_resume(job, main)

    return {"version": 1, "found_on": found, "fetched": len(jobs),
            "duplicates": len(jobs) - len(items) - len(previously_seen),
            "previously_seen": len(previously_seen), "main": main, "backup": backup}


def tracker_rows(plan):
    """Prepare literal rows for the private online tracker."""
    def rows(jobs, backup=False):
        result = [HEADERS]
        for job in jobs:
            note = "Outside your filters" if not job["matches_filters"] else ""
            result.append([
                plan["found_on"], job["companyName"], job["title"], job["link"], "", "", "", str(job["fit"]),
                "Backup" if backup else "New", note, "", job["location"], job["postedAt"], "",
            ])
        return result

    return {"Main": rows(plan["main"]), "Backup": rows(plan["backup"], backup=True)}


def validate_shortlist(items, plan):
    if plan.get("version") != 1 or len(plan["main"]) > SHORTLIST_LIMIT:
        raise ValueError("Expected a saved NightCrawler search plan")
    main = {job["id"]: job for job in plan["main"]}
    for item in items:
        selected = main.get(item["id"])
        if selected is None or any(item["job"].get(k) != selected[k] for k in ("link", "title", "companyName")):
            raise ValueError("Only jobs on Main can enter the search drafting batch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local JSON with filter decisions and posting details")
    parser.add_argument("--tracker", action="store_true", help="Prepare Sheet rows from a previously saved search plan")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(tracker_rows(data) if args.tracker else plan_search(**data), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"Cannot prepare the search output: {error}\n")
