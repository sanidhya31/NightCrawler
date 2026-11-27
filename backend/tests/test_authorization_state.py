import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.fernet import Fernet

from nightcrawler.store import Store


def test_upgrade_preserves_session_and_connection(tmp_path):
    path = tmp_path / "db"
    key = Fernet.generate_key().decode()
    store = Store(path, key)
    user = store.activate(store.invite())
    store.connect(user["user_id"], "apify", "id", "test-secret")
    with store.db() as db:
        db.execute("DROP TABLE authorization_attempts")
        db.execute("PRAGMA user_version=0")
    upgraded = Store(path, key)
    token = user["access_token"]
    assert upgraded.authenticate(token) == user["user_id"]
    assert upgraded.secret(user["user_id"], "apify") == "test-secret"
    state = upgraded.begin_authorization(token, "apify")
    other = upgraded.activate(upgraded.invite())["access_token"]
    assert upgraded.consume_authorization(other, "apify", state) is None
    assert upgraded.consume_authorization(token, "github", state) is None
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: upgraded.consume_authorization(token, "apify", state), range(2)))
    assert results.count(user["user_id"]) == 1
    assert results.count(None) == 1


def test_callback_requires_current_attempt_and_active_session(tmp_path):
    store = Store(tmp_path / "db", Fernet.generate_key().decode())
    token = store.activate(store.invite())["access_token"]
    old = store.begin_authorization(token, "apify")
    state = store.begin_authorization(token, "apify")
    assert store.consume_authorization(token, "apify", old) is None
    with store.db() as db:
        db.execute("UPDATE authorization_attempts SET expires=0")
    assert store.consume_authorization(token, "apify", state) is None
    state = store.begin_authorization(token, "apify")
    store.disconnect(store.authenticate(token), "apify")
    assert store.consume_authorization(token, "apify", state) is None
    state = store.begin_authorization(token, "apify")
    store.logout(token)
    assert store.consume_authorization(token, "apify", state) is None
    with pytest.raises(ValueError):
        store.begin_authorization(token, "apify")


def test_newer_database_is_left_untouched(tmp_path):
    path = tmp_path / "db"
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA user_version=2")
    with pytest.raises(RuntimeError):
        Store(path, Fernet.generate_key().decode())
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT name FROM sqlite_master").fetchall() == []
