"""Operator-only local configuration bootstrap. Never prints generated secrets."""
import os
import secrets
from pathlib import Path
from cryptography.fernet import Fernet


def main():
    path = Path(".env")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise SystemExit(".env already exists; preserved existing keys.")
    with os.fdopen(fd, "w") as file:
        file.write(f"NIGHTCRAWLER_ADMIN_TOKEN={secrets.token_urlsafe(48)}\n")
        file.write(f"NIGHTCRAWLER_ENCRYPTION_KEY={Fernet.generate_key().decode()}\n")
        file.write("NIGHTCRAWLER_DB=data/onboarding.sqlite3\n")
    print("Created protected .env. Back it up securely; losing its key makes stored credentials unreadable.")


if __name__ == "__main__":
    main()
