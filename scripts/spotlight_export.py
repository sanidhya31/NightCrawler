"""Replace NightCrawler's Desktop Spotlight export with verified local files."""

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from search_plan import posting_key


MARKER = ".nightcrawler-export"


def safe_name(label):
    value = re.sub(r"[^\w.-]+", "-", label, flags=re.UNICODE).strip(".-_")
    return value[:65] or "document"


def lock_export(handle):
    if os.name == "nt":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)


def replace_export(jobs, spotlight):
    target = spotlight / "NightCrawler"
    if target.is_symlink() or (target.exists() and not (target / MARKER).is_file()):
        raise ValueError("The existing Spotlight/NightCrawler folder belongs to the user")
    if not target.exists():
        recoverable = [path for path in spotlight.glob(".nightcrawler-*/previous") if (path / MARKER).is_file()]
        if len(recoverable) > 1:
            raise ValueError("Multiple Spotlight recovery folders exist")
        if recoverable:
            recoverable[0].rename(target)
    links = set()
    count = 0
    stage = Path(tempfile.mkdtemp(prefix=".nightcrawler-", dir=spotlight))
    previous = stage / "previous"
    try:
        pending = stage / target.name
        pending.mkdir(mode=0o700)
        (pending / MARKER).touch()
        for job in jobs:
            key = posting_key(job["link"])
            if key in links:
                raise ValueError("Each selected posting can be exported once per batch")
            links.add(key)
            if not isinstance(job.get("files"), dict) or not job["files"]:
                raise ValueError("A selected posting has no verified local documents")
            suffix = hashlib.sha256(key.encode()).hexdigest()[:10]
            folder = pending / f"{safe_name(job['company'])}-{safe_name(job['role'])}-{suffix}"
            folder.mkdir(mode=0o700)
            for label, record in job["files"].items():
                source = Path(record["path"])
                if not source.is_absolute() or source.is_symlink() or source.suffix.lower() not in {".pdf", ".tex"}:
                    raise ValueError("Spotlight accepts verified local PDF or LaTeX source files")
                if not source.is_file():
                    raise ValueError("A selected document was not downloaded")
                data = source.read_bytes()
                if hashlib.sha256(data).hexdigest() != record["sha256"]:
                    raise ValueError("A downloaded document does not match the verified version")
                if source.suffix.lower() == ".pdf" and not data.startswith(b"%PDF-"):
                    raise ValueError("A selected document is not a PDF")
                with (folder / (safe_name(label) + source.suffix.lower())).open("xb") as output:
                    output.write(data)
                count += 1
        if target.exists():
            target.rename(previous)
        try:
            pending.rename(target)
        except OSError:
            if previous.exists():
                previous.rename(target)
            raise
    finally:
        # Keep a recoverable copy if even the rollback rename failed.
        if not previous.exists() or target.exists():
            shutil.rmtree(stage)
    return {"folder": str(target), "jobs": len(links), "files": count, "spotlight_done": sorted(links)}


def export_spotlight(jobs, desktop):
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("Select jobs in Spotlight before exporting")
    desktop = desktop.expanduser()
    if not desktop.is_dir():
        raise ValueError("This host cannot find the user's Desktop folder")
    spotlight = desktop / "Spotlight"
    if spotlight.is_symlink():
        raise ValueError("The Spotlight destination is a shortcut")
    spotlight.mkdir(mode=0o700, exist_ok=True)
    lock = spotlight / ".nightcrawler-export-lock"
    if lock.is_symlink():
        raise ValueError("The Spotlight lock is a shortcut")
    with lock.open("a+b") as handle:
        try:
            lock_export(handle)
        except OSError as error:
            raise ValueError("A Spotlight export is already in progress") from error
        return replace_export(jobs, spotlight)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", type=Path, help="JSON list of selected jobs and verified document paths/hashes")
    parser.add_argument("--desktop", type=Path, default=Path.home() / "Desktop")
    args = parser.parse_args()
    try:
        jobs = json.loads(args.selection.read_text(encoding="utf-8"))
        print(json.dumps(export_spotlight(jobs, args.desktop)))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(2, f"Could not export Spotlight: {error}\n")
