"""Prepare the persistent mount and run Uvicorn as an unprivileged user."""

import os
from pathlib import Path

DATA_DIR = Path("/var/data/nightcrawler")
SERVICE_UID = 10001


def main():
    os.umask(0o077)
    DATA_DIR.mkdir(exist_ok=True)
    if DATA_DIR.is_symlink() or not DATA_DIR.is_dir():
        raise RuntimeError("Invalid NightCrawler data directory.")
    os.chown(DATA_DIR, SERVICE_UID, SERVICE_UID)
    os.setgroups([])
    os.setgid(SERVICE_UID)
    os.setuid(SERVICE_UID)
    os.environ["HOME"] = "/home/nightcrawler"
    os.environ["NIGHTCRAWLER_DATA_DIR"] = str(DATA_DIR)
    port = str(int(os.environ.get("PORT", "10000")))
    os.execvp("uvicorn", [
        "uvicorn", "nightcrawler.connector:create_app", "--factory", "--workers", "1",
        "--host", "0.0.0.0", "--port", port, "--no-access-log", "--log-level", "warning",
        "--limit-concurrency", "64",
    ])


if __name__ == "__main__":
    main()
