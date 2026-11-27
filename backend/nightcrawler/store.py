"""Persistent tenant state. Credentials are encrypted; access tokens are hashed."""
import hashlib
import json
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from cryptography.fernet import Fernet


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class Store:
    def __init__(self, path: Path, encryption_key: str):
        self.cipher = Fernet(encryption_key.encode())
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 1:
                raise RuntimeError("Database requires a newer NightCrawler version.")
            if version == 0:
                schema = '''
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, created REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS invites (
                    hash TEXT PRIMARY KEY, expires REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS sessions (
                    hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS connections (
                    user_id TEXT NOT NULL REFERENCES users(id), provider TEXT NOT NULL,
                    account_id TEXT NOT NULL, secret BLOB NOT NULL, verified REAL NOT NULL,
                    PRIMARY KEY(user_id, provider), UNIQUE(provider, account_id));
                CREATE TABLE authorization_attempts (
                    state_hash TEXT PRIMARY KEY, session_hash TEXT NOT NULL
                    REFERENCES sessions(hash) ON DELETE CASCADE, provider TEXT NOT NULL,
                    expires REAL NOT NULL, UNIQUE(session_hash, provider));
                '''
                for statement in schema.strip().rstrip(";").split(";"):
                    db.execute(statement)
                db.execute("PRAGMA user_version=1")
        path.chmod(0o600)

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def invite(self, lifetime: int = 86400) -> str:
        code = secrets.token_urlsafe(32)
        with self.db() as db:
            db.execute("INSERT INTO invites(hash, expires) VALUES (?, ?)",
                       (digest(code), time.time() + lifetime))
        return code

    def activate(self, code: str):
        user_id = secrets.token_hex(16)
        token = secrets.token_urlsafe(32)
        with self.db() as db:
            # Atomic claim prevents concurrent reuse of a one-time invitation.
            changed = db.execute(
                "UPDATE invites SET used=1 WHERE hash=? AND used=0 AND expires>?",
                (digest(code), time.time())).rowcount
            if not changed:
                raise ValueError("Invitation is invalid, expired, or already used.")
            db.execute("INSERT INTO users VALUES (?, ?)", (user_id, time.time()))
            db.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                       (digest(token), user_id, time.time() + 86400 * 7))
        return {"user_id": user_id, "access_token": token, "expires_in": 86400 * 7,
                "token_type": "bearer"}

    def authenticate(self, token: str):
        with self.db() as db:
            row = db.execute("SELECT user_id FROM sessions WHERE hash=? AND expires>?",
                             (digest(token), time.time())).fetchone()
        return row["user_id"] if row else None

    def begin_authorization(self, session_token: str, provider: str) -> str:
        state = secrets.token_urlsafe(32)
        session_hash = digest(session_token)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            now = time.time()
            if not db.execute("SELECT 1 FROM sessions WHERE hash=? AND expires>?",
                              (session_hash, now)).fetchone():
                raise ValueError("Sign in to NightCrawler.")
            db.execute("DELETE FROM authorization_attempts WHERE expires<=?", (now,))
            db.execute("""INSERT INTO authorization_attempts VALUES (?, ?, ?, ?)
                ON CONFLICT(session_hash, provider) DO UPDATE SET
                state_hash=excluded.state_hash, expires=excluded.expires""",
                (digest(state), session_hash, provider, now + 600))
        return state

    def consume_authorization(self, session_token: str, provider: str, state: str):
        session_hash = digest(session_token)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            now = time.time()
            row = db.execute("SELECT user_id FROM sessions WHERE hash=? AND expires>?",
                             (session_hash, now)).fetchone()
            if row is None:
                return None
            used = db.execute("""DELETE FROM authorization_attempts WHERE
                state_hash=? AND session_hash=? AND provider=? AND expires>?""",
                (digest(state), session_hash, provider, now)).rowcount
            return row["user_id"] if used else None

    def logout(self, token: str):
        with self.db() as db:
            db.execute("DELETE FROM sessions WHERE hash=?", (digest(token),))

    def exists(self, user_id: str):
        with self.db() as db:
            return db.execute("SELECT 1 FROM users WHERE id=?", (user_id,)).fetchone() is not None

    def connect(self, user_id: str, provider: str, account_id: str, token: str):
        # Include tenant identity inside ciphertext to detect accidental row swaps.
        payload = json.dumps({"user_id": user_id, "provider": provider, "token": token})
        encrypted = self.cipher.encrypt(payload.encode())
        with self.db() as db:
            db.execute('''INSERT INTO connections VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, provider) DO UPDATE SET
                account_id=excluded.account_id, secret=excluded.secret, verified=excluded.verified''',
                (user_id, provider, account_id, encrypted, time.time()))

    def secret(self, user_id: str, provider: str):
        with self.db() as db:
            row = db.execute("SELECT secret FROM connections WHERE user_id=? AND provider=?",
                             (user_id, provider)).fetchone()
        if row is None:
            return None
        payload = json.loads(self.cipher.decrypt(row["secret"]))
        if payload["user_id"] != user_id or payload["provider"] != provider:
            raise ValueError("Credential owner mismatch")
        return payload["token"]

    def disconnect(self, user_id: str, provider: str):
        with self.db() as db:
            db.execute("""DELETE FROM authorization_attempts WHERE provider=? AND session_hash IN
                (SELECT hash FROM sessions WHERE user_id=?)""", (provider, user_id))
            db.execute("DELETE FROM connections WHERE user_id=? AND provider=?", (user_id, provider))

    def connections(self, user_id: str):
        with self.db() as db:
            rows = db.execute("SELECT provider, verified FROM connections WHERE user_id=?",
                              (user_id,)).fetchall()
        return {row["provider"]: row["verified"] for row in rows}
